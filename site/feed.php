<?php
$f = $_GET['f'] ?? '';
if (!preg_match('#^(jobs\.json|courses\.json|spotlight/[A-Za-z0-9._-]+)$#', $f)) { http_response_code(404); exit; }
$u = 'https://raw.githubusercontent.com/dmcbroom94-creator/triple9-jobs/main/' . $f;
$ctx = stream_context_create(['http'=>['timeout'=>15,'header'=>"User-Agent: Triple9Careers\r\n"]]);
$data = @file_get_contents($u, false, $ctx);
if ($data === false) { http_response_code(502); exit; }
$ext = strtolower(pathinfo($f, PATHINFO_EXTENSION));
$types = ['json'=>'application/json','jpg'=>'image/jpeg','jpeg'=>'image/jpeg','png'=>'image/png','svg'=>'image/svg+xml'];
header('Content-Type: ' . ($types[$ext] ?? 'application/octet-stream'));
header('Cache-Control: public, max-age=300');
echo $data;
