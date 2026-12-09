/* Preview only. A/B/C selections are actual chat replies, never local clicks. */
const dialog = document.getElementById('zoom');
const zoomContent = document.getElementById('zoom-content');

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
