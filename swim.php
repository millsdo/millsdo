<?php
// FAA SWIM relay endpoint for MEM Approach.
// POST (from our own relay server, with the shared token): stores the latest Memphis snapshot.
// GET (from the site): returns it. Only aircraft data the relay already filtered is ever stored.
require __DIR__ . '/swim-token.php';
$file = __DIR__ . '/data/swim.json';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
  $tok = $_SERVER['HTTP_X_FEED_TOKEN'] ?? '';
  if (!is_string($tok) || !hash_equals(SWIM_TOKEN, $tok)) { http_response_code(403); exit('forbidden'); }
  $body = file_get_contents('php://input', false, null, 0, 3000000);
  $j = json_decode($body, true);
  if (!is_array($j) || !isset($j['t'])) { http_response_code(400); exit('bad json'); }
  @mkdir(__DIR__ . '/data', 0755, true);
  $tmp = $file . '.' . getmypid() . '.tmp';
  file_put_contents($tmp, json_encode($j, JSON_UNESCAPED_SLASHES));
  rename($tmp, $file);
  echo 'ok'; exit;
}
header('Content-Type: application/json');
header('Cache-Control: no-store');
if (!is_file($file) || time() - filemtime($file) > 60) { echo '{"stale":true}'; exit; }
readfile($file);
