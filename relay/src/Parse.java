import org.w3c.dom.*;
import javax.xml.parsers.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.regex.Pattern;

/**
 * Turns FAA STDDS messages (ASDE-X surface position reports and STARS terminal track / flight plan
 * records) into a small per-aircraft state, keyed by track number. Reports can be "delta" encoded
 * (only changed fields), so each one is merged into what we already know about that track.
 * Element names are matched without namespaces, and several spellings are accepted.
 */
public class Parse {
  public static final class Track {
    public String id, hex, cs, type, tgt, dep, dest, status;
    public double lat = Double.NaN, lon = Double.NaN, alt = Double.NaN, spd = Double.NaN, hdg = Double.NaN;
    public long seen;               // when we last heard about it (ms, our clock)
    public String src;              // "asdex" or "tais"
  }
  public static final class Plan { public String cs, hex, type, dep, dest, airport, entryFix, exitFix; public long seen; public boolean fromFixm; }

  public final Map<String, Track> tracks = new HashMap<>();   // "asdex:123" / "tais:456"
  public final Map<String, Plan> plans = new HashMap<>();     // by callsign
  public long messages, reports, fixmMessages, fixmFlights, fixmKept, bytesStdds, bytesFixm;
  // Airports the site shows: SFDPS (Memphis Center flight plans) entries are kept only when one end is one of these
  public static final Set<String> AREA = new HashSet<>(Arrays.asList("KMEM", "KOLV", "KNQA", "M01", "2M8", "KAWM", "KFYE"));
  public final Set<String> unknownRoots = new TreeSet<>();

  private static final DocumentBuilderFactory DBF = DocumentBuilderFactory.newInstance();
  static { try { DBF.setNamespaceAware(false); DBF.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true); } catch (Exception e) {} }

  public void accept(String xml, long now) { accept(xml, now, false); }
  public void accept(String xml, long now, boolean fixmFeed) {
    if (fixmFeed){ fixmMessages++; bytesFixm += xml.length(); } else { messages++; bytesStdds += xml.length(); }
    Document d;
    try { d = DBF.newDocumentBuilder().parse(new ByteArrayInputStream(xml.getBytes(StandardCharsets.UTF_8))); }
    catch (Exception e) { return; }
    Element root = d.getDocumentElement();
    boolean any = false;
    for (Element pr : all(root, "positionReport")) { asdex(pr, now); any = true; }
    for (Element rec : all(root, "record")) { if (first(rec, "track") != null || first(rec, "flightPlan") != null) { tais(rec, now); any = true; } }
    for (Element fl : all(root, "flight")) { if (first(fl, "flightIdentification") != null) { fixm(fl, now); any = true; } }
    if (!any) unknownRoots.add(local(root.getTagName()));
  }

  private void asdex(Element pr, long now) {
    String tn = text(pr, "track", "trackNum", "trackNumber");
    if (tn == null) return;
    reports++;
    Track t = tracks.computeIfAbsent("asdex:" + tn, k -> { Track x = new Track(); x.id = k; x.src = "asdex"; return x; });
    t.seen = now;
    Element pos = first(pr, "position");
    Element p = pos != null ? pos : pr;
    t.lat = num(p, t.lat, "latitude", "lat");
    t.lon = num(p, t.lon, "longitude", "lon");
    t.alt = num(pr, t.alt, "altitude");
    Element mv = first(pr, "movement");
    Element m = mv != null ? mv : pr;
    t.spd = num(m, t.spd, "speed", "groundSpeed");
    t.hdg = num(m, t.hdg, "heading", "course", "track_angle");
    t.cs = str(pr, t.cs, "acid", "aircraftId", "callsign", "callSign");
    t.hex = hex(str(pr, t.hex, "acAddress", "aircraftAddress", "modeSAddress", "icaoAddress"));
    t.type = str(pr, t.type, "acType", "aircraftType");
    t.tgt = str(pr, t.tgt, "tgtType", "targetType");
    t.dep = str(pr, t.dep, "departureAirport", "dep", "origin");
    t.dest = str(pr, t.dest, "destinationAirport", "arrivalAirport", "dest", "destination");
    t.status = str(pr, t.status, "status");
  }

  private void tais(Element rec, long now) {
    Element tr = first(rec, "track"), fp = first(rec, "flightPlan");
    String tn = tr != null ? text(tr, "trackNum", "trackNumber") : null;
    String cs = fp != null ? text(fp, "acid", "aircraftId", "callsign") : null;
    String hex = hex(tr != null ? text(tr, "acAddress", "aircraftAddress") : null);
    if (tn != null) {
      reports++;
      Track t = tracks.computeIfAbsent("tais:" + tn, k -> { Track x = new Track(); x.id = k; x.src = "tais"; return x; });
      t.seen = now;
      t.lat = num(tr, t.lat, "lat", "latitude"); t.lon = num(tr, t.lon, "lon", "longitude");
      t.alt = num(tr, t.alt, "reportedAltitude", "altitude");
      t.hex = hex != null ? hex : t.hex;
      if (cs != null) t.cs = cs;
      if (fp != null) t.type = str(fp, t.type, "acType", "aircraftType");
    }
    if (cs != null) {
      Plan p = plans.computeIfAbsent(cs, k -> { Plan x = new Plan(); x.cs = k; return x; });
      p.seen = now;
      if (hex != null) p.hex = hex;
      p.type = str(fp, p.type, "acType", "aircraftType");
      p.airport = str(fp, p.airport, "airport");
      p.entryFix = str(fp, p.entryFix, "entryFix");
      p.exitFix = str(fp, p.exitFix, "exitFix");
      p.dep = str(fp, p.dep, "departureAirport", "depAirport", "origin");
      p.dest = str(fp, p.dest, "destinationAirport", "destAirport", "arrivalAirport", "destination");
    }
  }

  // SFDPS (FIXM) flight: callsign, filed departure and arrival airports, type, Mode S address. Values are attributes.
  private void fixm(Element fl, long now) {
    fixmFlights++;
    String cs = attr(first(fl, "flightIdentification"), "aircraftIdentification");
    if (cs == null) return;
    String dep = attr(first(fl, "departure"), "departurePoint"), dest = attr(first(fl, "arrival"), "arrivalPoint");
    Element st = first(fl, "flightStatus"); String status = attr(st, "fltStatus");
    Plan old = plans.get(cs);
    if (status != null && status.toUpperCase().contains("CANCEL")) { if (old != null && old.fromFixm) { old.dep = null; old.dest = null; } return; }
    boolean ours = (dep != null && AREA.contains(dep)) || (dest != null && AREA.contains(dest));
    if (!ours && (old == null || !old.fromFixm)) return;
    fixmKept++;
    Plan p = plans.computeIfAbsent(cs, k -> { Plan x = new Plan(); x.cs = k; return x; });
    p.seen = now; p.fromFixm = true;
    if (dep != null && dep.matches("[A-Z0-9]{3,4}")) p.dep = dep;
    if (dest != null && dest.matches("[A-Z0-9]{3,4}")) p.dest = dest;
    String type = text(fl, "icaoModelIdentifier"); if (type != null && type.matches("[A-Z0-9]{2,4}")) p.type = type;
    String a = anyAttr(fl, "aircraftAddress"); String h = hex(a); if (h != null) p.hex = h;
  }
  static String attr(Element e, String name) { if (e == null) return null; for (int i = 0; i < e.getAttributes().getLength(); i++) { Node n = e.getAttributes().item(i); if (local(n.getNodeName()).equals(name)) { String v = n.getNodeValue().trim(); return v.isEmpty() ? null : v; } } return null; }
  static String anyAttr(Element root, String name) {
    String v = attr(root, name); if (v != null) return v;
    NodeList nl = root.getElementsByTagName("*");
    for (int i = 0; i < nl.getLength(); i++) { v = attr((Element) nl.item(i), name); if (v != null) return v; }
    return null;
  }

  // Airline-style callsigns only (three letters, then a number): private aircraft, which the FAA's
  // LADD privacy list can cover, are never passed on.
  public static final Pattern AIRLINE = Pattern.compile("^[A-Z]{3}[0-9]{1,4}[A-Z]{0,2}$");
  public static boolean shareable(String cs) { return cs != null && AIRLINE.matcher(cs).matches(); }

  public String snapshot(long now) {
    tracks.values().removeIf(t -> now - t.seen > 60000);
    plans.values().removeIf(p -> now - p.seen > 4 * 3600000L);
    StringBuilder sb = new StringBuilder(8192);
    sb.append("{\"t\":").append(now).append(",\"ground\":[");
    boolean f = true;
    for (Track t : tracks.values()) {
      if (!"asdex".equals(t.src) || now - t.seen > 15000 || !shareable(t.cs) || Double.isNaN(t.lat) || Double.isNaN(t.lon)) continue;
      if (t.tgt != null && t.tgt.toLowerCase().contains("vehicle")) continue;
      if (!f) sb.append(','); f = false;
      sb.append('{');
      kv(sb, "id", t.id, true); kv(sb, "cs", t.cs, false); kv(sb, "hex", t.hex, false); kv(sb, "type", t.type, false);
      kv(sb, "dep", t.dep, false); kv(sb, "dest", t.dest, false);
      kn(sb, "lat", t.lat); kn(sb, "lon", t.lon); kn(sb, "alt", t.alt); kn(sb, "spd", t.spd); kn(sb, "hdg", t.hdg);
      sb.append(",\"age\":").append(now - t.seen).append('}');
    }
    sb.append("],\"plans\":{");
    f = true;
    for (Plan p : plans.values()) {
      if (!shareable(p.cs)) continue;
      if (!f) sb.append(','); f = false;
      sb.append(q(p.cs)).append(":{");
      kv(sb, "hex", p.hex, true); kv(sb, "type", p.type, false); kv(sb, "dep", p.dep, false); kv(sb, "dest", p.dest, false);
      kv(sb, "airport", p.airport, false); kv(sb, "entry", p.entryFix, false); kv(sb, "exit", p.exitFix, false);
      sb.append('}');
    }
    sb.append("},\"stats\":{\"messages\":").append(messages).append(",\"reports\":").append(reports)
      .append(",\"fixm\":").append(fixmMessages).append(",\"fixmKept\":").append(fixmKept)
      .append(",\"mbStdds\":").append(Math.round(bytesStdds / 1e4) / 100.0).append(",\"mbFixm\":").append(Math.round(bytesFixm / 1e4) / 100.0).append("}}");
    return sb.toString();
  }

  // ---------- helpers ----------
  static String local(String n) { int i = n.indexOf(':'); return i < 0 ? n : n.substring(i + 1); }
  static List<Element> all(Element root, String name) {
    List<Element> out = new ArrayList<>();
    if (local(root.getTagName()).equals(name)) out.add(root);
    NodeList nl = root.getElementsByTagName("*");
    for (int i = 0; i < nl.getLength(); i++) { Element e = (Element) nl.item(i); if (local(e.getTagName()).equals(name)) out.add(e); }
    return out;
  }
  static Element first(Element root, String name) {
    NodeList nl = root.getElementsByTagName("*");
    for (int i = 0; i < nl.getLength(); i++) { Element e = (Element) nl.item(i); if (local(e.getTagName()).equals(name)) return e; }
    return null;
  }
  static String text(Element root, String... names) {
    for (String n : names) { Element e = first(root, n); if (e != null) { String s = e.getTextContent().trim(); if (!s.isEmpty() && first(e, "*") == null) return s; if (!s.isEmpty() && e.getElementsByTagName("*").getLength() == 0) return s; } }
    return null;
  }
  static String str(Element root, String keep, String... names) { if (root == null) return keep; String s = text(root, names); return s != null ? s : keep; }
  static double num(Element root, double keep, String... names) {
    String s = text(root, names); if (s == null) return keep;
    try { return Double.parseDouble(s); } catch (NumberFormatException e) { return keep; }
  }
  static String hex(String s) {
    if (s == null) return null; s = s.trim().toLowerCase();
    if (s.matches("[0-9a-f]{6}")) return s;
    if (s.matches("[0-7]{8}")) return String.format("%06x", Integer.parseInt(s, 8));   // some feeds send octal
    return null;
  }
  static String q(String s) { return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\""; }
  static void kv(StringBuilder sb, String k, String v, boolean first) { if (v == null) { if (first) sb.append("\"_\":0"); return; } if (!first) sb.append(','); sb.append(q(k)).append(':').append(q(v)); }
  static void kn(StringBuilder sb, String k, double v) { if (!Double.isNaN(v)) sb.append(",\"").append(k).append("\":").append(Math.round(v * 1e6) / 1e6); }
}
