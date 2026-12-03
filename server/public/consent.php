<?php

declare(strict_types=1);

require dirname(__DIR__) . '/app/site.php';
security_headers();
header('Content-Type: text/html; charset=UTF-8');
echo render_view('consent', config());
