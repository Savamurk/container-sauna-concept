<?php

declare(strict_types=1);

require dirname(__DIR__) . '/app/site.php';
security_headers();
$cfg = config();
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    [$status, $result] = [405, ['message' => 'Заявку можно отправить из формы.']];
} elseif (!enabled($cfg)) {
    [$status, $result] = [503, ['message' => 'Форма заказов пока недоступна. Свяжитесь по телефону.']];
} elseif ((int) ($_SERVER['CONTENT_LENGTH'] ?? 0) > 8192) {
    [$status, $result] = [413, ['message' => 'Данные заявки слишком большие. Проверьте заполнение полей.']];
} else {
    try {
        [$status, $result] = submit_lead($cfg, $_POST);
    } catch (Throwable $error) {
        error_log('Sauna lead storage failed: ' . get_class($error));
        [$status, $result] = [503, ['message' => 'Заявка не принята. Попробуйте позже или свяжитесь по телефону.']];
    }
}

http_response_code($status);
if (str_contains($_SERVER['HTTP_ACCEPT'] ?? '', 'application/json')) {
    header('Content-Type: application/json; charset=UTF-8');
    echo json_encode($result, JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR);
    exit;
}

header('Content-Type: text/html; charset=UTF-8');
$title = $status === 200 ? 'Заявка получена' : 'Заявка не отправлена';
$message = $status === 200 ? 'Свяжемся с вами по указанному номеру.' : $result['message'];
$html = render_view('privacy', $cfg);
$html = preg_replace_callback('~<title>.*?</title>~s', fn () => '<title>' . escaped($title) . '</title>', $html, 1);
echo preg_replace_callback('~<h1>.*?</main>~s', fn () => '<h1>' . escaped($title) . '</h1><div class="legal-copy"><p>'
    . escaped($message) . '</p><p><a href="./#request">Вернуться к заявке</a></p></div></main>', $html, 1);
