import javax.jms.*;
import javax.naming.Context;
import javax.naming.InitialContext;
import java.io.*;
import java.net.URI;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;

/**
 * MEM Approach FAA SWIM relay.
 * Connects to the FAA SWIM Cloud Distribution Service (Solace JMS, compressed, as the SCDS terms require),
 * reads the Memphis STDDS subscription (ASDE-X surface + STARS track/flight plan), and every 2 seconds
 * posts a small snapshot of airline flights to memapproach.com. Run as a service; it exits on any
 * connection error so systemd restarts it.
 */
public class Relay {
  public static void main(String[] args) throws Exception {
    Properties cfg = new Properties();
    try (Reader r = Files.newBufferedReader(Paths.get(args.length > 0 ? args[0] : "relay.properties"))) { cfg.load(r); }
    String url = need(cfg, "jms.url"), vpn = need(cfg, "jms.vpn"), user = need(cfg, "jms.user"), pass = need(cfg, "jms.password");
    String cfName = need(cfg, "jms.cf"), queue = need(cfg, "jms.queue");
    String post = need(cfg, "post.url"), token = need(cfg, "post.token");
    int dump = Integer.parseInt(cfg.getProperty("dump", "0"));

    Parse parse = new Parse();
    // Feed 1: STDDS (Memphis surface + terminal). If it drops, exit so systemd restarts everything.
    open(cfg, "jms", url, vpn, user, pass, cfName, queue, parse, false, dump, () -> System.exit(2));   // systemd restarts us
    System.out.println("connected to " + url + " vpn " + vpn + " queue " + queue);
    // Feed 2 (optional): SFDPS flight plans from Memphis Center (jms2.vpn / jms2.queue; same server, user and password unless set).
    // Its failures never stop feed 1: it just retries every minute.
    if (cfg.getProperty("jms2.queue") != null && !cfg.getProperty("jms2.queue").isBlank()) {
      Thread t2 = new Thread(() -> {
        while (true) {
          // the "lost" flag is set under the lock, and we wait in a loop on it: if the connection drops before we start
          // waiting (or the wait wakes up spuriously), we still see it, instead of waiting forever
          final Object lock = new Object();
          final boolean[] isLost = {false};
          Connection c2 = null;
          try {
            c2 = open(cfg, "jms2", cfg.getProperty("jms2.url", url).trim(), need(cfg, "jms2.vpn"), cfg.getProperty("jms2.user", user).trim(),
                 cfg.getProperty("jms2.password", pass).trim(), cfg.getProperty("jms2.cf", cfName).trim(), need(cfg, "jms2.queue"),
                 parse, true, Integer.parseInt(cfg.getProperty("dump2", "0")), () -> { synchronized (lock) { isLost[0] = true; lock.notifyAll(); } });
            System.out.println("connected to SFDPS queue " + cfg.getProperty("jms2.queue"));
            synchronized (lock) { while (!isLost[0]) lock.wait(); }
            System.err.println("SFDPS connection lost, retrying in 60 s");
          } catch (InterruptedException ie) { return; }
          catch (Exception e) { System.err.println("SFDPS connect failed (retrying in 60 s): " + e); }
          finally { closeQuietly(c2); }              // closed here, never inside the connection's own exception callback
          try { Thread.sleep(60000); } catch (InterruptedException ie) { return; }
        }
      }, "sfdps");
      t2.setDaemon(true); t2.start();
    }

    HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build();
    long lastLog = 0, lastTn = 0;
    while (true) {
      Thread.sleep(2000);
      String json; long now = System.currentTimeMillis();
      json = parse.snapshot(now);   // snapshot() locks the shared state itself
      try {
        HttpResponse<String> r = http.send(HttpRequest.newBuilder(URI.create(post)).timeout(Duration.ofSeconds(10))
            .header("Content-Type", "application/json").header("X-Feed-Token", token)
            .POST(HttpRequest.BodyPublishers.ofString(json, StandardCharsets.UTF_8)).build(), HttpResponse.BodyHandlers.ofString());
        if (r.statusCode() != 200) System.err.println("post " + r.statusCode() + " " + r.body());
      } catch (Exception e) { System.err.println("post failed: " + e); }
      if (now - lastTn > 20000) {                 // statewide plans for Volunteer Skies and Bama Skies, every 20 s
        lastTn = now;
        for (String area : new String[] {"tn", "al"})
        try {
          HttpResponse<String> r = http.send(HttpRequest.newBuilder(URI.create(post + "?area=" + area)).timeout(Duration.ofSeconds(10))
              .header("Content-Type", "application/json").header("X-Feed-Token", token)
              .POST(HttpRequest.BodyPublishers.ofString(parse.snapshotState(now, area.equals("tn") ? Parse.TN : Parse.AL), StandardCharsets.UTF_8)).build(), HttpResponse.BodyHandlers.ofString());
          if (r.statusCode() != 200) System.err.println("post " + area + " " + r.statusCode() + " " + r.body());
        } catch (Exception e) { System.err.println("post " + area + " failed: " + e); }
      }
      if (now - lastLog > 60000) {
        lastLog = now;
        synchronized (parse) { System.out.println("messages " + parse.messages + ", reports " + parse.reports + ", tracks " + parse.tracks.size() + ", plans " + parse.plans.size() + ", SFDPS messages " + parse.fixmMessages + " (kept " + parse.fixmKept + "), MB in: STDDS " + Math.round(parse.bytesStdds / 1e4) / 100.0 + " SFDPS " + Math.round(parse.bytesFixm / 1e4) / 100.0 + (parse.unknownRoots.isEmpty() ? "" : ", other message types " + parse.unknownRoots)); }
      }
    }
  }
  // Opens one feed and returns its connection (the caller closes it). Anything that fails part way closes what was opened.
  static Connection open(Properties cfg, String name, String url, String vpn, String user, String pass, String cfName, String queue,
                   Parse parse, boolean fixm, int dump, Runnable onLost) throws Exception {
    Hashtable<String, Object> env = new Hashtable<>();
    env.put(Context.INITIAL_CONTEXT_FACTORY, "com.solacesystems.jndi.SolJNDIInitialContextFactory");
    env.put(Context.PROVIDER_URL, url);
    env.put(Context.SECURITY_PRINCIPAL, user);
    env.put(Context.SECURITY_CREDENTIALS, pass);
    env.put("Solace_JMS_VPN", vpn);
    env.put("Solace_JMS_CompressionLevel", 9);              // SCDS terms: keep compression enabled
    env.put("Solace_JMS_SSL_ValidateCertificate", Boolean.parseBoolean(cfg.getProperty("ssl.validate", "true")));
    env.put("Solace_JMS_JNDI_ReconnectRetries", 3);
    env.put("Solace_JMS_ReconnectRetries", 20);
    env.put("Solace_JMS_ReconnectRetryWait", 3000);
    ConnectionFactory cf;
    InitialContext ctx = new InitialContext(env);
    try { cf = (ConnectionFactory) ctx.lookup(cfName); } finally { try { ctx.close(); } catch (Exception x) {} }
    Connection conn = cf.createConnection(user, pass);
    try {
    Session session = conn.createSession(false, Session.AUTO_ACKNOWLEDGE);
    MessageConsumer consumer = session.createConsumer(session.createQueue(queue));
    final int[] dumped = {0};
    Path dumpDir = Paths.get(fixm ? "samples-sfdps" : "samples");
    if (dump > 0) Files.createDirectories(dumpDir);
    consumer.setMessageListener(m -> {
      try {
        String xml = body(m);
        if (xml == null) return;
        parse.accept(xml, System.currentTimeMillis(), fixm);   // parses outside the lock, merges inside it
        if (dump > 0 && dumped[0] < dump) { Files.writeString(dumpDir.resolve(String.format("msg-%04d.xml", dumped[0]++)), xml); }
      } catch (Exception e) { System.err.println(name + " message: " + e); }
    });
    // don't close the connection from inside its own callback (that can deadlock the client): just report it
    conn.setExceptionListener(e -> { System.err.println(name + " connection lost: " + e); onLost.run(); });
    conn.start();
    return conn;
    } catch (Exception e) { closeQuietly(conn); throw e; }
  }
  static void closeQuietly(Connection c) { if (c != null) try { c.close(); } catch (Exception x) {} }
  static final long MAX_BODY = 16L << 20;   // 16 MB: far bigger than any real SWIM message
  static String body(Message m) throws JMSException {
    if (m instanceof TextMessage) return ((TextMessage) m).getText();
    if (m instanceof BytesMessage) {
      BytesMessage b = (BytesMessage) m; long len = b.getBodyLength();
      if (len < 0 || len > MAX_BODY) { System.err.println("skipping a message of " + len + " bytes"); return null; }
      byte[] buf = new byte[(int) len], chunk = new byte[65536]; int off = 0;
      while (off < buf.length) {                 // readBytes may return fewer bytes than asked: keep reading until done
        int n = b.readBytes(chunk, Math.min(chunk.length, buf.length - off)); if (n <= 0) break;
        System.arraycopy(chunk, 0, buf, off, n); off += n;
      }
      return new String(buf, 0, off, StandardCharsets.UTF_8);
    }
    return null;
  }
  static String need(Properties p, String k) { String v = p.getProperty(k); if (v == null || v.isBlank() || v.contains("PASTE")) throw new IllegalArgumentException("set " + k + " in relay.properties"); return v.trim(); }
}
