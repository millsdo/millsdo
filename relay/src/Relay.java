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

    InitialContext ctx = new InitialContext(env);
    ConnectionFactory cf = (ConnectionFactory) ctx.lookup(cfName);
    Connection conn = cf.createConnection(user, pass);
    Session session = conn.createSession(false, Session.AUTO_ACKNOWLEDGE);
    MessageConsumer consumer = session.createConsumer(session.createQueue(queue));

    Parse parse = new Parse();
    final int[] dumped = {0};
    Path dumpDir = Paths.get("samples");
    if (dump > 0) Files.createDirectories(dumpDir);
    consumer.setMessageListener(m -> {
      try {
        String xml = body(m);
        if (xml == null) return;
        synchronized (parse) { parse.accept(xml, System.currentTimeMillis()); }
        if (dumped[0] < dump) { Files.writeString(dumpDir.resolve(String.format("msg-%04d.xml", dumped[0]++)), xml); }
      } catch (Exception e) { System.err.println("message: " + e); }
    });
    conn.setExceptionListener(e -> { System.err.println("connection lost: " + e); System.exit(2); });
    conn.start();
    System.out.println("connected to " + url + " queue " + queue);

    HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build();
    long lastLog = 0;
    while (true) {
      Thread.sleep(2000);
      String json; long now = System.currentTimeMillis();
      synchronized (parse) { json = parse.snapshot(now); }
      try {
        HttpResponse<String> r = http.send(HttpRequest.newBuilder(URI.create(post)).timeout(Duration.ofSeconds(10))
            .header("Content-Type", "application/json").header("X-Feed-Token", token)
            .POST(HttpRequest.BodyPublishers.ofString(json, StandardCharsets.UTF_8)).build(), HttpResponse.BodyHandlers.ofString());
        if (r.statusCode() != 200) System.err.println("post " + r.statusCode() + " " + r.body());
      } catch (Exception e) { System.err.println("post failed: " + e); }
      if (now - lastLog > 60000) {
        lastLog = now;
        synchronized (parse) { System.out.println("messages " + parse.messages + ", reports " + parse.reports + ", tracks " + parse.tracks.size() + ", plans " + parse.plans.size() + (parse.unknownRoots.isEmpty() ? "" : ", other message types " + parse.unknownRoots)); }
      }
    }
  }
  static String body(Message m) throws JMSException {
    if (m instanceof TextMessage) return ((TextMessage) m).getText();
    if (m instanceof BytesMessage) { BytesMessage b = (BytesMessage) m; byte[] buf = new byte[(int) b.getBodyLength()]; b.readBytes(buf); return new String(buf, StandardCharsets.UTF_8); }
    return null;
  }
  static String need(Properties p, String k) { String v = p.getProperty(k); if (v == null || v.isBlank() || v.contains("PASTE")) throw new IllegalArgumentException("set " + k + " in relay.properties"); return v.trim(); }
}
