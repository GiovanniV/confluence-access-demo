'use strict';
document.querySelectorAll('[data-editor-copy]').forEach(button => {
  button.addEventListener('click', async () => {
    const helper = button.closest('.editor-helper');
    const input = helper.querySelector('input');
    const status = helper.querySelector('[role="status"]');
    try {
      await navigator.clipboard.writeText(input.value);
      status.textContent = 'File and line copied.';
    } catch {
      input.focus();
      input.select();
      status.textContent = 'File and line selected.';
    }
  });
});
