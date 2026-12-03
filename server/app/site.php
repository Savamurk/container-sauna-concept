<?php

declare(strict_types=1);

const LEAD_TTL = 31536000;
const RATE_SECONDS = 900;

function config(): array
{
    $example = require __DIR__ . '/config.example.php';
    $file = __DIR__ . '/config.php';
    return is_file($file) ? array_replace($example, require $file) : $example;
}

function contact(): array
{
    return json_decode(file_get_contents(__DIR__ . '/contact.json'), true, flags: JSON_THROW_ON_ERROR);
}

function enabled(array $cfg): bool
{
    $parts = parse_url($cfg['site_url']);
    $scheme = $parts['scheme'] ?? '';
    $host = $parts['host'] ?? '';
    $local = PHP_SAPI === 'cli-server' && $scheme === 'http' && in_array($host, ['127.0.0.1', 'localhost'], true);
    return $cfg['enabled'] === true && $cfg['storage_in_russia'] === true
        && ($scheme === 'https' || $local)
        && $host !== ''
        && filter_var($cfg['site_url'], FILTER_VALIDATE_URL)
        && !isset($parts['user']) && !isset($parts['pass'])
        && !isset($parts['query']) && !isset($parts['fragment'])
        && trim($cfg['operator_name']) !== '' && trim($cfg['operator_details']) !== ''
        && strlen($cfg['secret']) >= 32
        && in_array('sqlite', PDO::getAvailableDrivers(), true);
}

function base_url(array $cfg): string
{
    return rtrim($cfg['site_url'], '/') . '/';
}

function escaped(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function security_headers(): void
{
    header_remove('X-Powered-By');
    header('X-Content-Type-Options: nosniff');
    header('Referrer-Policy: strict-origin-when-cross-origin');
    header("Content-Security-Policy: default-src 'self'; img-src 'self'; style-src 'self' 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'");
    header('Cache-Control: no-store');
}

function session_for(array $cfg): void
{
    if (session_status() !== PHP_SESSION_ACTIVE) {
        session_start([
            'use_strict_mode' => true,
            'cookie_httponly' => true,
            'cookie_samesite' => 'Lax',
            'cookie_secure' => parse_url($cfg['site_url'], PHP_URL_SCHEME) === 'https',
        ]);
    }
}

function new_submission(): string
{
    return bin2hex(random_bytes(24));
}

function substitute(string $html, array $cfg): string
{
    $usesMail = $cfg['notify'] === true && filter_var($cfg['mail_from'], FILTER_VALIDATE_EMAIL);
    return strtr($html, [
        '%%SITE_URL%%' => escaped(base_url($cfg)),
        '%%OPERATOR_NAME%%' => escaped(trim($cfg['operator_name'])),
        '%%OPERATOR_DETAILS%%' => escaped(', ' . trim($cfg['operator_details'])),
        '%%NOTIFICATION_POLICY%%' => $usesMail ? 'Имя и телефон также поступают на почту оператора через его почтовый сервис.' : '',
        '%%NOTIFICATION_CONSENT%%' => $usesMail ? 'Оператор также получает имя и телефон на свою почту, чтобы ответить на обращение.' : '',
    ]);
}

function consent_document(array $cfg): string
{
    return substitute(file_get_contents(__DIR__ . '/launch/consent.html'), $cfg);
}

function render_view(string $view, array $cfg): string
{
    if (!enabled($cfg)) {
        $html = file_get_contents(__DIR__ . '/preview/' . $view . '.html');
        return strtr($html, ['href="consent.html"' => 'href="consent.php"', 'href="privacy.html"' => 'href="privacy.php"']);
    }
    $html = substitute(file_get_contents(__DIR__ . '/launch/' . $view . '.html'), $cfg);
    if ($view !== 'index') {
        return $html;
    }
    session_for($cfg);
    $_SESSION['csrf'] ??= new_submission();
    $html = strtr($html, ['%%CSRF%%' => $_SESSION['csrf'], '%%SUBMISSION%%' => new_submission(), '%%CONSENT_VERSION%%' => hash('sha256', consent_document($cfg))]);
    session_write_close();
    return $html;
}

function lead_db(): PDO
{
    $private = __DIR__ . '/private';
    if (!is_dir($private) && !@mkdir($private, 0700) && !is_dir($private)) {
        throw new RuntimeException('Could not create private storage');
    }
    $db = new PDO('sqlite:' . $private . '/requests.sqlite3', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
    $db->exec('PRAGMA busy_timeout = 3500');
    $db->exec('CREATE TABLE IF NOT EXISTS leads (
        id INTEGER PRIMARY KEY, submission TEXT NOT NULL UNIQUE, created INTEGER NOT NULL,
        name TEXT NOT NULL, phone TEXT NOT NULL, consent_version TEXT NOT NULL, client_key TEXT
    )');
    $db->exec('CREATE INDEX IF NOT EXISTS rate_idx ON leads (client_key, created)');
    $db->exec('CREATE TABLE IF NOT EXISTS consent_versions (version TEXT PRIMARY KEY, document TEXT NOT NULL)');
    return $db;
}

function clean_leads(PDO $db, int $now): void
{
    $db->prepare('DELETE FROM leads WHERE created <= ?')->execute([$now - LEAD_TTL]);
    $db->prepare('UPDATE leads SET client_key = NULL WHERE client_key IS NOT NULL AND created < ?')
       ->execute([$now - RATE_SECONDS]);
}

function field(array $post, string $name): string
{
    $value = $post[$name] ?? '';
    return is_string($value) ? trim($value) : '';
}

function clean_phone(string $value): string
{
    if (!preg_match('/^\+?[\d ().\-\x{2010}-\x{2013}]+$/uD', $value)) {
        return '';
    }
    $digits = preg_replace('/\D/', '', $value);
    if (preg_match('/^[78]\d{10}$/D', $digits)) {
        return '+7' . substr($digits, 1);
    }
    if (preg_match('/^[3489]\d{9}$/D', $digits)) {
        return '+7' . $digits;
    }
    return preg_match('/^\+[1-689]/', $value) && preg_match('/^\d{8,15}$/D', $digits) ? '+' . $digits : '';
}

function send_notification(array $cfg, string $name, string $phone, int $id): void
{
    if ($cfg['notify'] !== true || !filter_var($cfg['mail_from'], FILTER_VALIDATE_EMAIL)) {
        return;
    }
    $subject = '=?UTF-8?B?' . base64_encode('Новая заявка на баню № ' . $id) . '?=';
    $body = "Заявка №{$id}\nИмя: {$name}\nТелефон: {$phone}\n";
    if (!@mail(contact()['email'], $subject, $body, [
        'From' => $cfg['mail_from'], 'Content-Type' => 'text/plain; charset=UTF-8',
    ])) {
        error_log('Sauna lead notification failed for record ' . $id);
    }
}

function submit_lead(array $cfg, array $post): array
{
    session_for($cfg);
    $expected = $_SESSION['csrf'] ?? '';
    session_write_close();
    if ($expected === '' || !hash_equals($expected, field($post, 'csrf'))) {
        return [403, ['message' => 'Обновите страницу и попробуйте ещё раз.']];
    }
    $submission = field($post, 'submission');
    if (!preg_match('/^[a-f0-9]{48}$/D', $submission) || field($post, 'website') !== '') {
        return [422, ['message' => 'Не удалось принять заявку. Проверьте поля и попробуйте ещё раз.']];
    }
    $name = field($post, 'name');
    if (!preg_match('/^[^\p{C}]{1,80}$/uD', $name) || !preg_match('/\p{L}/u', $name)) {
        return [422, ['field' => 'name', 'message' => 'Укажите имя, до 80 знаков.']];
    }
    $phone = clean_phone(field($post, 'phone'));
    if ($phone === '') {
        return [422, ['field' => 'phone', 'message' => 'Укажите номер телефона. Например, +7 900 000-00-00.']];
    }
    if (field($post, 'consent') !== 'yes') {
        return [422, ['field' => 'consent', 'message' => 'Отметьте согласие на обработку данных.']];
    }

    $document = consent_document($cfg);
    $version = hash('sha256', $document);
    if (!hash_equals($version, field($post, 'consent_version'))) {
        return [409, ['message' => 'Текст согласия обновился. Откройте страницу заново.']];
    }
    $client = hash_hmac('sha256', $_SERVER['REMOTE_ADDR'] ?? 'local', $cfg['secret']);
    $db = lead_db();
    $now = time();
    $db->exec('BEGIN IMMEDIATE');
    try {
        clean_leads($db, $now);
        $test = $db->prepare('SELECT id FROM leads WHERE submission = ?');
        $test->execute([$submission]);
        if ($test->fetchColumn()) {
            $db->exec('COMMIT');
            return [200, ['submission' => new_submission()]];
        }

        $test = $db->prepare('SELECT COUNT(*) FROM leads WHERE client_key = ? AND created >= ?');
        $test->execute([$client, $now - RATE_SECONDS]);
        if ((int) $test->fetchColumn() >= 5) {
            $db->exec('COMMIT');
            return [429, ['message' => 'Заявок было слишком много. Попробуйте позже или позвоните нам.']];
        }

        $db->prepare('INSERT OR IGNORE INTO consent_versions (version, document) VALUES (?, ?)')->execute([$version, $document]);
        $db->prepare('INSERT INTO leads (submission, created, name, phone, consent_version, client_key) VALUES (?, ?, ?, ?, ?, ?)')
           ->execute([$submission, $now, $name, $phone, $version, $client]);
        $id = (int) $db->lastInsertId();
        $db->exec('COMMIT');
    } catch (Throwable $error) {
        $db->exec('ROLLBACK');
        throw $error;
    }
    send_notification($cfg, $name, $phone, $id);
    return [200, ['submission' => new_submission()]];
}
