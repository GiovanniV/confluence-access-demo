// I copy the exact page link because testing two look-alike URLs would prove the wrong thing.
// The browser profile remains the responsibility of the signed-in user; this helper only copies
// text and changes what labels are visible.
// Giovanni Venegas · Design and implementation review notes.
'use strict';
// I report copy success in an accessible status line. No command runs when a presenter copies a URL.
const statusLine = document.querySelector('.copy-status');
// I make the login labels easy to hide before sharing the screen; this does not change account or access state.
const toggle = document.querySelector('#toggle-logins');
toggle?.addEventListener('click', () => {
  const hidden = document.body.classList.toggle('hide-logins');
  toggle.textContent = hidden ? 'Show login emails' : 'Hide login emails';
  toggle.setAttribute('aria-pressed', String(hidden));
});
// I copy the actual destination rather than automatically opening it in whichever browser profile happens to be active.
document.querySelectorAll('[data-copy-url],[data-copy-email]').forEach(button => {
  button.addEventListener('click', async () => {
    const url = button.dataset.copyUrl;
    // I resolve local role routes into absolute URLs so they can be pasted into a different Chrome profile.
    const value = url ? new URL(url, window.location.origin).href : button.dataset.copyEmail;
    try {
      await navigator.clipboard.writeText(value);
      statusLine.textContent = url ? 'Copied. Paste the URL in the matching Chrome profile.' : 'Login email copied.';
    // If clipboard access is blocked, I offer a manual copy without changing the destination.
    } catch {
      if (url) window.prompt('Copy this URL and paste it in the matching profile:', value);
      else statusLine.textContent = 'Clipboard unavailable. Select the login email on the account card.';
    }
  });
});

// The note jumps to the relevant excerpt and leaves GitHub line links available as separate actions.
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
    // I record the highlighted line in the local URL without a server request.
    history.replaceState(null, '', note.hash);
  });
});
