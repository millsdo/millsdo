<?php
// MEM Approach data relay for Hostinger (replaces the Netlify proxy rules).
// Only these upstream services can be reached, with plain paths only, so the relay can't be abused as an open proxy.
$UP = [
  'adsb'   => ['https://api.adsb.lol/', 3],
  'adsbfi' => ['https://opendata.adsb.fi/', 3],
  'apl'    => ['https://api.airplanes.live/', 3],   // airplanes.live: free, non-commercial, 1 request a second
  'wx'     => ['https://aviationweather.gov/api/data/', 300],
  'iem'    => ['https://mesonet.agron.iastate.edu/', 300],
  'routes' => ['https://api.adsbdb.com/', 21600],
  'osm'    => ['https://overpass-api.de/api/interpreter', 86400],
  'nas'    => ['https://nasstatus.faa.gov/', 60],
  'tt'     => ['https://api.tomtom.com/traffic/map/4/tile/flow/relative0/', 120],   // live road speeds; key added here, never sent to browsers
];
// map data has several public mirrors; try each until one answers
$OSM_MIRRORS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter',
                'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'];
// what we pass back to the browser; anything else is sent as plain text, so an upstream page can never run as ours
$SAFE_TYPES = ['image/png', 'application/json', 'application/geo+json', 'application/osm3s+json', 'text/plain', 'text/csv', 'text/xml', 'application/xml'];

header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');
header('Content-Type: text/plain; charset=utf-8');   // error messages are plain text; replaced below for real data

$svc = $_GET['svc'] ?? '';
if (!is_string($svc) || !isset($UP[$svc])) { http_response_code(404); exit('unknown service'); }
[$base, $ttl] = $UP[$svc];

// Paths are plain: letters, digits, dot, dash, underscore and slashes between them. No "..", no "//", no "@", no "\",
// no percent-encoding, nothing that could turn into another host or climb out of the service's base address.
$path = $_GET['path'] ?? '';
if (!is_string($path) || strlen($path) > 300 || !preg_match('#^[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*/?$|^$#', $path) || strpos($path, '..') !== false) {
  http_response_code(400); exit('bad path');
}
$q = $_GET; unset($q['svc'], $q['path']);
$url = $base . $path . ($q ? '?' . http_build_query($q) : '');
$method = $_SERVER['REQUEST_METHOD'] ?? '';
$post = $method === 'POST';
if ($svc === 'osm' ? !$post : $method !== 'GET') { http_response_code(405); header('Allow: ' . ($svc === 'osm' ? 'POST' : 'GET')); exit('method not allowed'); }   // map data is POST only, everything else GET only
if ($svc === 'tt') {
  // only plain traffic tiles: zoom/x/y.png inside the map, nothing else, with the TomTom key from a file kept off GitHub
  if ($q || !preg_match('#^(1[0-4])/(\d{1,5})/(\d{1,5})\.png\z#', $path, $tm) || (int)$tm[2] >= (1 << (int)$tm[1]) || (int)$tm[3] >= (1 << (int)$tm[1])) { http_response_code(400); exit('bad tile'); }
  if (!is_file(__DIR__ . '/tomtom-key.php')) { http_response_code(503); exit('traffic not set up'); }
  require __DIR__ . '/tomtom-key.php';
  if (!defined('TOMTOM_KEY') || !is_string(TOMTOM_KEY) || !preg_match('/^[A-Za-z0-9]{16,64}\z/', TOMTOM_KEY)) { http_response_code(503); exit('traffic not set up'); }
  $url = $base . $path . '?key=' . TOMTOM_KEY;
}
$body = null;
if ($post) {
  $body = file_get_contents('php://input', false, null, 0, 200001);
  if ($body === false || strlen($body) > 200000) { http_response_code(413); exit('request too large'); }
}

// Short shared cache: many viewers share one upstream request every few seconds
$cacheDir = sys_get_temp_dir() . '/memapproach';
@mkdir($cacheDir, 0700, true);
$key = $cacheDir . '/' . sha1($svc === 'osm' ? 'osm|' . $body : $url);
function cache_read($key, $ttl){
  if ($ttl <= 0 || !is_file($key) || time() - filemtime($key) >= $ttl) return null;
  $raw = @file_get_contents($key);
  if ($raw === false || strpos($raw, "\n") === false) return null;
  return explode("\n", $raw, 2);
}
function cache_write($key, $ctype, $data){
  $tmp = $key . '.' . getmypid() . '.tmp';
  if (@file_put_contents($tmp, $ctype . "\n" . $data) !== false) @rename($tmp, $key); else @unlink($tmp);
}
// now and then, clear cache files older than two days
if (mt_rand(1, 200) === 1) foreach ((array)glob($cacheDir . '/*') as $f) if (is_file($f) && time() - filemtime($f) > 172800) @unlink($f);

function safe_type($ctype, $safe){
  $base = strtolower(trim(explode(';', (string)$ctype)[0]));
  return in_array($base, $safe, true) ? $ctype : 'text/plain; charset=utf-8';
}
if ($hit = cache_read($key, $ttl)) {
  header('Content-Type: ' . safe_type($hit[0], $SAFE_TYPES)); header('X-Relay-Cache: hit'); echo $hit[1]; exit;
}

// Back-off: when an upstream says "too many requests" (429) or fails (5xx), stop asking it for a while (15 s, doubling to
// 2 min while it keeps refusing) and hand viewers the last good answer (up to 2 min old) instead of an error.
$coolF = $cacheDir . '/cool-' . $svc;   // per feed: once a feed refuses us, every request to it backs off
function cool_left($f){ if (!is_file($f)) return 0; $s = (int)@file_get_contents($f); return max(0, filemtime($f) + $s - time()); }
function serve_stale($key, $SAFE_TYPES){
  if ($old = cache_read($key, 120)) { header('Content-Type: ' . safe_type($old[0], $SAFE_TYPES)); header('X-Relay-Cache: stale'); echo $old[1]; return true; }
  return false;
}
if ($svc !== 'osm' && cool_left($coolF) > 0) {
  if (serve_stale($key, $SAFE_TYPES)) exit;
  http_response_code(503); header('Retry-After: ' . cool_left($coolF)); exit('upstream busy');
}

function relay($url, $post, $body, $timeout, $follow = true){
  $ch = curl_init($url);
  curl_setopt_array($ch, [
    CURLOPT_RETURNTRANSFER => true, CURLOPT_FOLLOWLOCATION => $follow, CURLOPT_MAXREDIRS => 3,
    CURLOPT_PROTOCOLS => CURLPROTO_HTTPS, CURLOPT_REDIR_PROTOCOLS => CURLPROTO_HTTPS,
    CURLOPT_CONNECTTIMEOUT => 5, CURLOPT_TIMEOUT => $timeout,
    CURLOPT_ENCODING => '', CURLOPT_USERAGENT => 'MEM-Approach/1.0 (live Memphis flight map; memapproach.com)',
  ]);
  if ($post) {
    curl_setopt($ch, CURLOPT_POST, true);
    curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
    curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: application/x-www-form-urlencoded', 'Accept: application/json']);
  }
  $data = curl_exec($ch);
  $code = curl_getinfo($ch, CURLINFO_RESPONSE_CODE) ?: 502;
  $ctype = curl_getinfo($ch, CURLINFO_CONTENT_TYPE) ?: 'text/plain';
  curl_close($ch);
  return [$data, $code, $ctype];
}
$jsonOk = false;
if ($svc === 'osm') {
  $t0 = time(); $data = false; $code = 502; $ctype = 'text/plain';
  foreach ($OSM_MIRRORS as $m) {
    $left = 50 - (time() - $t0); if ($left < 5) break;            // never hold a worker more than ~50 s in all
    [$data, $code, $ctype] = relay($m, true, $body ?? '', min(25, $left));
    if ($data !== false && $code === 200 && json_decode($data) !== null){ $jsonOk = true; break; }   // a real JSON answer
    $data = false;                                                   // this mirror failed: don't pass its error page on
  }
} else {
  [$data, $code, $ctype] = relay($url, false, null, 15, $svc !== 'tt');   // never follow a redirect with the TomTom key on it
}
if ($svc !== 'osm' && ($data === false || $code === 429 || $code >= 500)) {
  $prev = is_file($coolF) && time() - filemtime($coolF) < 600 ? (int)@file_get_contents($coolF) : 0;
  @file_put_contents($coolF, (string)min(120, max(15, $prev * 2)));
  if (serve_stale($key, $SAFE_TYPES)) exit;
} elseif ($code === 200 && is_file($coolF)) @unlink($coolF);
if ($data === false) { http_response_code(502); exit('upstream unreachable'); }
http_response_code($code);
header('Content-Type: ' . safe_type($ctype, $SAFE_TYPES));
// only keep good answers: non-empty, and JSON where the service is a JSON service
$jsonSvc = $svc !== 'tt' && (in_array($svc, ['adsb', 'adsbfi', 'routes', 'osm'], true) || stripos($path . '?' . http_build_query($q), 'json') !== false);   // look at the request, not the URL (it can carry a key)
$tileOk = $svc !== 'tt' || stripos((string)$ctype, 'image/png') === 0;
if ($code === 200 && $tileOk && $ttl > 0 && strlen($data) > 0 && (!$jsonSvc || $jsonOk || json_decode($data) !== null)) cache_write($key, $ctype, $data);
if ($svc === 'tt' && $code !== 200) { header('Content-Type: text/plain; charset=utf-8'); exit('traffic tile unavailable'); }   // never pass on an upstream error (it could quote the request)
echo $data;
