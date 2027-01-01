<?php
// FAA SWIM relay endpoint for MEM Approach.
// POST (from our own relay server, with the shared token): stores the latest Memphis snapshot.
// GET (from the site): returns it. Only aircraft data the relay already filtered is ever stored.
header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');
header('Content-Type: text/plain; charset=utf-8');   // error messages; the snapshot itself is sent as JSON below
$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';
if (!in_array($method, ['GET', 'HEAD', 'POST'], true)) { http_response_code(405); header('Allow: GET, HEAD, POST'); exit('method not allowed'); }
if (!is_file(__DIR__ . '/swim-token.php')) { http_response_code(503); exit('not configured'); }
require __DIR__ . '/swim-token.php';
if (!defined('SWIM_TOKEN') || !is_string(SWIM_TOKEN) || SWIM_TOKEN === '') { http_response_code(503); exit('not configured'); }
$dir = __DIR__ . '/data';
$area = $_GET['area'] ?? '';
$state = in_array($area, ['tn', 'al'], true);             // statewide filed plans (Volunteer Skies, Bama Skies), sent every 20 s
$file = $dir . ($state ? "/swim-$area.json" : '/swim.json');
if ($method === 'POST') {
  $tok = $_SERVER['HTTP_X_FEED_TOKEN'] ?? '';
  if (!is_string($tok) || !hash_equals(SWIM_TOKEN, $tok)) { http_response_code(403); exit('forbidden'); }
  $body = file_get_contents('php://input', false, null, 0, 3000001);
  if ($body === false) { http_response_code(400); exit('no body'); }
  if (strlen($body) > 3000000) { http_response_code(413); exit('too large'); }
  $j = json_decode($body, true);
  if (!is_array($j) || !isset($j['t']) || !is_numeric($j['t'])) { http_response_code(400); exit('bad json'); }
  $t = $j['t'] > 1e11 ? $j['t'] / 1000 : $j['t'];                       // relay sends milliseconds
  if (abs(time() - $t) > 300) { http_response_code(400); exit('bad timestamp'); }
  if (!is_dir($dir)) @mkdir($dir, 0750, true);
  $out = json_encode($j, JSON_UNESCAPED_SLASHES);
  if ($out === false) { http_response_code(500); exit('encode failed'); }
  $tmp = $file . '.' . getmypid() . '.tmp';
  if (@file_put_contents($tmp, $out) === false || !@rename($tmp, $file)) { @unlink($tmp); http_response_code(500); exit('write failed'); }
  echo 'ok'; exit;
}
header('Content-Type: application/json');
if (!is_file($file) || time() - filemtime($file) > ($state ? 120 : 60)) { http_response_code(503); if ($method !== 'HEAD') echo '{"stale":true}'; exit; }
if ($method === 'HEAD') exit;
readfile($file);
