import org.w3c.dom.*;
import javax.xml.XMLConstants;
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
  // Volunteer Skies (/tn/): every paved public airport in the state. Its plans go out in their own, slower snapshot.
  public static final Set<String> TN = new HashSet<>(Arrays.asList("KGZS", "KPVE", "0M4", "KHZD", "KGHM", "2M8", "KCHA", "KCKV", "KRZR", "KJAU", "KFGU", "M04", "KCSV", "M02", "KDYR", "KLUG", "KUCY", "KFYE", "KFYM", "KUOS", "KGKT", "M01", "KTGC", "KGCY", "M29", "KRVN", "KPHT", "M93", "M53", "0M5", "1A7", "KMKL", "M15", "2A1", "KJWN", "0A4", "6A4", "KDKX", "3M7", "2M2", "M54", "8A3", "KAPT", "2A0", "1A3", "KMRC", "KTYS", "KMMI", "KMEM", "KNQA", "KMNV", "KMOR", "KMBT", "KXNX", "KBNA", "3A2", "0M3", "1M5", "0M2", "KSZY", "KRKW", "KSNH", "KSCX", "KSYI", "0A3", "KMQY", "M91", "KTRI", "KTHA", "KSRB", "KRNC", "0A9", "M08", "KBGF"));
  // Bama Skies (bamaskies.com): the same for Alabama
  public static final Set<String> AL = new HashSet<>(Arrays.asList("0J0", "KBFZ", "KANB", "26A", "0R1", "KAUO", "1R8", "KEKY", "0A8", "M22", "KBHM", "12J", "09A", "61A", "14J", "KPYP", "02A", "11A", "9A4", "KSEM", "KCMD", "KDYA", "KDHN", "KEDN", "3A7", "KGZH", "0J4", "04A", "07A", "33J", "KAIV", "7A0", "KJKA", "8A1", "KCQF", "5M0", "M38", "KHDL", "5R4", "KMDQ", "KHSV", "4A9", "4R3", "4R9", "M55", "7A3", "1A4", "KPRN", "KHAB", "KSCD", "KBFM", "KMOB", "KMVC", "KMGM", "06A", "3M8", "KGAD", "KMSL", "71J", "1M4", "1A9", "KDCU", "M95", "7A5", "20A", "5R1", "4A6", "KEET", "79J", "KPLR", "2R5", "7A6", "KASN", "KALX", "KTOI", "KTCL", "A08", "KJFX", "KEUF", "08A"));
  static boolean in(Set<String> set, Plan p) { return (p.dep != null && set.contains(p.dep)) || (p.dest != null && set.contains(p.dest)); }
  public final Set<String> unknownRoots = new TreeSet<>();   // capped (see accept) so odd messages can't grow it forever
  static final int MAX_TRACKS = 5000, MAX_PLANS = 20000, MAX_ROOTS = 40;

  // XML from the feed is parsed with every external-entity / DTD feature off (no XXE, no entity expansion bombs).
  // Each setting is tried on its own and a failure is logged, never silently skipped.
  private static final DocumentBuilderFactory DBF = DocumentBuilderFactory.newInstance();
  static {
    DBF.setNamespaceAware(false);
    DBF.setXIncludeAware(false);
    DBF.setExpandEntityReferences(false);
    feature("http://apache.org/xml/features/disallow-doctype-decl", true);
    feature("http://xml.org/sax/features/external-general-entities", false);
    feature("http://xml.org/sax/features/external-parameter-entities", false);
    feature("http://apache.org/xml/features/nonvalidating/load-external-dtd", false);
    feature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
    try { DBF.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, ""); DBF.setAttribute(XMLConstants.ACCESS_EXTERNAL_SCHEMA, ""); }
    catch (IllegalArgumentException e) { System.err.println("XML parser: can't block external DTD/schema access: " + e); }
  }
  private static void feature(String f, boolean on) {
    try { DBF.setFeature(f, on); } catch (ParserConfigurationException e) { System.err.println("XML parser: can't set " + f + " = " + on + ": " + e); }
  }
  // one parser per thread (DocumentBuilder isn't thread-safe), so the two feeds can parse at the same time
  private static final ThreadLocal<DocumentBuilder> DB = ThreadLocal.withInitial(() -> {
    try {
      DocumentBuilder b = DBF.newDocumentBuilder();
      b.setErrorHandler(new org.xml.sax.helpers.DefaultHandler());   // bad messages are skipped quietly, not printed to the log
      return b;
    } catch (ParserConfigurationException e) { throw new IllegalStateException(e); }
  });

  public void accept(String xml, long now) { accept(xml, now, false); }
  // The slow part (parsing the XML) runs outside the lock; only merging into the shared state is synchronized, so the
  // poster thread taking a snapshot never waits on a parse.
  public void accept(String xml, long now, boolean fixmFeed) {
    Document d;
    try { DocumentBuilder b = DB.get(); d = b.parse(new ByteArrayInputStream(xml.getBytes(StandardCharsets.UTF_8))); }
    catch (Exception e) { d = null; }
    synchronized (this) {
      if (fixmFeed){ fixmMessages++; bytesFixm += xml.length(); } else { messages++; bytesStdds += xml.length(); }
      if (d != null) merge(d, now);
    }
  }
  private void merge(Document d, long now) {
    Element root = d.getDocumentElement();
    boolean any = false;
    for (Element pr : all(root, "positionReport")) { asdex(pr, now); any = true; }
    for (Element rec : all(root, "record")) { if (first(rec, "track") != null || first(rec, "flightPlan") != null) { tais(rec, now); any = true; } }
    for (Element fl : all(root, "flight")) { if (first(fl, "flightIdentification") != null) { fixm(fl, now); any = true; } }
    if (!any && unknownRoots.size() < MAX_ROOTS) unknownRoots.add(local(root.getTagName()));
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
    if (status != null && status.toUpperCase(Locale.ROOT).contains("CANCEL")) { if (old != null && old.fromFixm) { old.dep = null; old.dest = null; } return; }
    boolean ours = (dep != null && (AREA.contains(dep) || TN.contains(dep) || AL.contains(dep))) || (dest != null && (AREA.contains(dest) || TN.contains(dest) || AL.contains(dest)));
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

  public synchronized String snapshot(long now) {
    tracks.values().removeIf(t -> now - t.seen > 60000);
    plans.values().removeIf(p -> now - p.seen > 4 * 3600000L);
    trim(tracks, MAX_TRACKS, t -> t.seen); trim(plans, MAX_PLANS, p -> p.seen);
    StringBuilder sb = new StringBuilder(8192);
    sb.append("{\"t\":").append(now).append(",\"ground\":[");
    boolean f = true;
    for (Track t : tracks.values()) {
      if (!"asdex".equals(t.src) || now - t.seen > 15000 || !shareable(t.cs) || !Double.isFinite(t.lat) || !Double.isFinite(t.lon)) continue;
      if (t.tgt != null && t.tgt.toLowerCase(Locale.ROOT).contains("vehicle")) continue;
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
      if (!shareable(p.cs) || (p.fromFixm && !in(AREA, p))) continue;      // the rest of Tennessee goes in snapshotState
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

  // Filed plans for flights to or from any airport in one state (TN or AL) (airline callsigns only, like everything we pass on)
  public synchronized String snapshotState(long now, Set<String> state) {
    StringBuilder sb = new StringBuilder(65536); sb.append("{\"t\":").append(now).append(",\"plans\":{"); boolean f = true;
    for (Plan p : plans.values()) {
      if (!shareable(p.cs) || p.dep == null || p.dest == null || now - p.seen > 2 * 3600000L || !in(state, p)) continue;
      if (!f) sb.append(','); f = false;
      sb.append(q(p.cs)).append(":{"); kv(sb, "dep", p.dep, true); kv(sb, "dest", p.dest, false); sb.append('}');
    }
    return sb.append("}}").toString();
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
    if (s == null) return null; s = s.trim().toLowerCase(Locale.ROOT);
    if (s.matches("[0-9a-f]{6}")) return s;
    if (s.matches("[0-7]{8}")) return String.format("%06x", Integer.parseInt(s, 8));   // some feeds send octal
    return null;
  }
  // full JSON string escaping: quotes, backslash and every control character (feeds can carry tabs, newlines, stray bytes)
  static String q(String s) {
    StringBuilder o = new StringBuilder(s.length() + 2).append('"');
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      switch (c) {
        case '"': o.append("\\\""); break;
        case '\\': o.append("\\\\"); break;
        case '\n': o.append("\\n"); break;
        case '\r': o.append("\\r"); break;
        case '\t': o.append("\\t"); break;
        default:
          if (c < 0x20 || c == 0x2028 || c == 0x2029) o.append(String.format("\\u%04x", (int) c)); else o.append(c);
      }
    }
    return o.append('"').toString();
  }
  // add a field to the object being written; the comma is decided by what's already there, so a missing first field
  // never leaves a dummy key or a stray comma
  private static void sep(StringBuilder sb) { if (sb.charAt(sb.length() - 1) != '{') sb.append(','); }
  static void kv(StringBuilder sb, String k, String v, boolean first) { if (v == null) return; sep(sb); sb.append(q(k)).append(':').append(q(v)); }
  static void kn(StringBuilder sb, String k, double v) { if (!Double.isFinite(v)) return; sep(sb); sb.append('"').append(k).append("\":").append(Math.round(v * 1e6) / 1e6); }
  // keep a map under its cap by dropping the entries heard from longest ago
  static <T> void trim(Map<String, T> m, int max, java.util.function.ToLongFunction<T> seen) {
    if (m.size() <= max) return;
    List<Map.Entry<String, T>> es = new ArrayList<>(m.entrySet());
    es.sort(Comparator.comparingLong(e -> seen.applyAsLong(e.getValue())));
    for (int i = 0, n = m.size() - max; i < n; i++) m.remove(es.get(i).getKey());
  }
}
