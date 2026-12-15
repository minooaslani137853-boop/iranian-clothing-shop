const filters = document.querySelector('.filters')
let timer, version = 0
filters?.querySelector('#q').addEventListener('input', () => {
  clearTimeout(timer)
  const id = ++version
  timer = setTimeout(async () => {
    const url = '/products?' + new URLSearchParams(new FormData(filters))
    const html = await (await fetch(url)).text()
    if (id !== version) return
    const doc = new DOMParser().parseFromString(html, 'text/html')
    for (const selector of ['#results', '#catalog .muted']) {
      if (doc.querySelector(selector)) document.querySelector(selector).replaceWith(doc.querySelector(selector))
    }
    document.querySelector('.picks')?.remove()
    history.replaceState(null, '', url)
  }, 300)
})
document.querySelectorAll('.thumbnail').forEach(button => {
  button.onclick = () => {
    document.querySelector('.detail-visual img').src = button.querySelector('img').src
  }
})
