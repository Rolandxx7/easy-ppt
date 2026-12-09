/* Local comparison interactions. Selecting never sends a message to an agent. */
const reply = document.getElementById('selection-reply');
const status = document.getElementById('selection-status');
const dialog = document.getElementById('zoom');
const zoomContent = document.getElementById('zoom-content');

document.querySelectorAll('[data-choose]').forEach(button => {
  button.addEventListener('click', async () => {
    document.querySelectorAll('article').forEach(card => card.classList.remove('selected'));
    button.closest('article').classList.add('selected');
    reply.value = button.dataset.reply;
    status.textContent = '已选中。请复制下面这句话，回到对话发送后再继续。';
    try {
      await navigator.clipboard.writeText(reply.value);
      status.textContent = '已复制。请回到对话粘贴发送；本页不会自动提交选择。';
    } catch (_) {
      reply.focus();
      reply.select();
      status.textContent = '浏览器未允许自动复制。请手动复制下面这句话，回到对话发送。';
    }
  });
});

document.querySelectorAll('[data-zoom]').forEach(button => {
  button.addEventListener('click', () => {
    const image = button.closest('article').querySelector('img');
    zoomContent.replaceChildren(image.cloneNode());
    if (typeof dialog.showModal === 'function') dialog.showModal();
    else dialog.setAttribute('open', '');
  });
});

document.getElementById('close-zoom').addEventListener('click', () => {
  if (typeof dialog.close === 'function') dialog.close();
  else dialog.removeAttribute('open');
});
