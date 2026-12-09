// GitHub is the primary source action. Copy is there when I want to stay local or need to share
// the filename and line. If the browser blocks clipboard access, I reveal the same text for
// manual copying instead of claiming success.
// Giovanni Venegas · Design and implementation review notes.
'use strict';
// I give the presenter a simple copy button for the project-relative file and line. This script never launches an editor or runs a shell.
document.querySelectorAll('[data-editor-copy]').forEach(button => {
  button.addEventListener('click', async () => {
    const helper = button.closest('.editor-helper');
    // I read only the matching source-location field inside this card.
    const input = helper.querySelector('input');
    const status = helper.querySelector('[role="status"]');
    // I use the browser clipboard when available and tell the presenter what was copied.
    try {
      await navigator.clipboard.writeText(input.value);
      status.textContent = 'File and line copied.';
    // If clipboard access is blocked, I reveal the fallback field for manual copying.
    } catch {
      input.hidden = false;
      input.focus();
      input.select();
      status.textContent = 'File and line selected.';
    }
  });
});
