<?php

declare(strict_types=1);

require __DIR__ . '/site.php';

if (PHP_SAPI !== 'cli') {
    http_response_code(404);
    exit;
}
$action = $argv[1] ?? '';
if (!in_array($action, ['list', 'purge', 'delete'], true)) {
    fwrite(STDERR, "php app/leads.php list | purge | delete ID\n");
    exit(2);
}
$db = lead_db();
clean_leads($db, time());
if ($action === 'list') {
    foreach ($db->query('SELECT id, created, name, phone, consent_version FROM leads ORDER BY id DESC') as $row) {
        echo json_encode([
            'id' => $row['id'], 'date' => gmdate('c', (int) $row['created']),
            'name' => $row['name'], 'phone' => $row['phone'], 'consent_version' => $row['consent_version'],
        ], JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR) . PHP_EOL;
    }
} elseif ($action === 'delete') {
    $id = $argv[2] ?? '';
    if (!ctype_digit($id) || (int) $id < 1) {
        fwrite(STDERR, "A positive numeric ID is required\n");
        exit(2);
    }
    $db->prepare('DELETE FROM leads WHERE id = ?')->execute([(int) $id]);
}
