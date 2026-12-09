'use strict';
const statusLine = document.querySelector('.copy-status');
const toggle = document.querySelector('#toggle-logins');
toggle?.addEventListener('click', () => {
  const hidden = document.body.classList.toggle('hide-logins');
  toggle.textContent = hidden ? 'Show login emails' : 'Hide login emails';
  toggle.setAttribute('aria-pressed', String(hidden));
});
document.querySelectorAll('[data-copy-url],[data-copy-email]').forEach(button => {
  button.addEventListener('click', async () => {
    const url = button.dataset.copyUrl;
    const value = url ? new URL(url, window.location.origin).href : button.dataset.copyEmail;
    try {
      await navigator.clipboard.writeText(value);
      statusLine.textContent = url ? 'Copied. Paste the URL in the matching Chrome profile.' : 'Login email copied.';
    } catch {
      if (url) window.prompt('Copy this URL and paste it in the matching profile:', value);
      else statusLine.textContent = 'Clipboard unavailable. Select the login email on the account card.';
    }
  });
});

document.querySelectorAll('[data-code-jump]').forEach(note => {
  note.addEventListener('click', event => {
    const box = document.querySelector('.source-lines');
    const line = document.querySelector(note.hash);
    if (!box || !line) return;
    event.preventDefault();
    document.querySelectorAll('.source-row[data-cue]').forEach(row => {
      row.classList.toggle('source-active', row.dataset.cue === note.dataset.codeJump);
    });
    box.scrollTop += line.getBoundingClientRect().top - box.getBoundingClientRect().top - 5;
    history.replaceState(null, '', note.hash);
  });
});
