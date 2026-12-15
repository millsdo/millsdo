<?php
// MEM Approach data relay for Hostinger (replaces the Netlify proxy rules).
// Only these upstream services can be reached, so the relay can't be abused as an open proxy.
$UP = [
  'adsb'   => ['https://api.adsb.lol/', 3],
  'adsbfi' => ['https://opendata.adsb.fi/', 3],
  'wx'     => ['https://aviationweather.gov/api/data/', 300],
  'iem'    => ['https://mesonet.agron.iastate.edu/', 300],
  'routes' => ['https://api.adsbdb.com/', 21600],
  'osm'    => ['https://overpass-api.de/api/interpreter', 0],
];
// map data has several public mirrors; try each until one answers
$OSM_MIRRORS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter',
                'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'];
$svc = $_GET['svc'] ?? '';
if (!isset($UP[$svc])) { http_response_code(404); exit('unknown service'); }
[$base, $ttl] = $UP[$svc];

$path = $_GET['path'] ?? '';
if (strpos($path, '..') !== false || preg_match('#^[a-z]+:#i', $path)) { http_response_code(400); exit('bad path'); }
$q = $_GET; unset($q['svc'], $q['path']);
$url = $base . $path . ($q ? '?' . http_build_query($q) : '');

$post = $_SERVER['REQUEST_METHOD'] === 'POST';
$body = $post ? file_get_contents('php://input') : null;

// Short shared cache: many viewers share one upstream request every few seconds
$cacheDir = sys_get_temp_dir() . '/memapproach';
@mkdir($cacheDir, 0700, true);
$key = $cacheDir . '/' . sha1($url . '|' . $body);
if ($ttl > 0 && is_file($key) && time() - filemtime($key) < $ttl) {
  [$ctype, $data] = explode("\n", file_get_contents($key), 2);
  header('Content-Type: ' . $ctype); header('X-Relay-Cache: hit'); echo $data; exit;
}

function relay($url, $post, $body){
  $ch = curl_init($url);
  curl_setopt_array($ch, [
    CURLOPT_RETURNTRANSFER => true, CURLOPT_FOLLOWLOCATION => true, CURLOPT_TIMEOUT => 40,
    CURLOPT_ENCODING => '', CURLOPT_USERAGENT => 'MEM-Approach/1.0 (live Memphis flight map; memapproach.com)',
  ]);
  if ($post) {
    curl_setopt($ch, CURLOPT_POST, true);
    curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
    curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: ' . ($_SERVER['CONTENT_TYPE'] ?? 'application/x-www-form-urlencoded'), 'Accept: application/json']);
  }
  $data = curl_exec($ch);
  $code = curl_getinfo($ch, CURLINFO_RESPONSE_CODE) ?: 502;
  $ctype = curl_getinfo($ch, CURLINFO_CONTENT_TYPE) ?: 'application/json';
  curl_close($ch);
  return [$data, $code, $ctype];
}
if ($svc === 'osm') {
  // map data rarely changes: cache a day
  $ttl = 86400;
  if (is_file($key) && time() - filemtime($key) < $ttl) { [$ctype, $data] = explode("\n", file_get_contents($key), 2); header('Content-Type: '.$ctype); echo $data; exit; }
  foreach ($OSM_MIRRORS as $m) { [$data, $code, $ctype] = relay($m, $post, $body); if ($data !== false && $code === 200 && strpos($ctype, 'json') !== false) break; }
} else {
  [$data, $code, $ctype] = relay($url, $post, $body);
}
if ($data === false) { http_response_code(502); exit('upstream unreachable'); }
http_response_code($code);
header('Content-Type: ' . $ctype);
header('Cache-Control: no-store');
if ($code === 200 && $ttl > 0) @file_put_contents($key, $ctype . "\n" . $data, LOCK_EX);
echo $data;
