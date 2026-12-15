const filters = document.querySelector('.filters')
let timer, version = 0
filters?.querySelector('#q').addEventListener('input', () => {
  clearTimeout(timer)
  const id = ++version
  timer = setTimeout(async () => {
    const url = '/products?' + new URLSearchParams(new FormData(filters))
    const results = document.querySelector("#results")
    results.setAttribute("aria-busy", "true")
    let html
    try { html = await (await fetch(url)).text() }
    catch { if(id === version) filters.requestSubmit(); return }
    finally { if(id === version) results.removeAttribute("aria-busy") }
    if (id !== version) return
    const doc = new DOMParser().parseFromString(html, 'text/html')
    for (const selector of ['#results', '#catalog .muted']) {
      if (doc.querySelector(selector)) document.querySelector(selector).replaceWith(doc.querySelector(selector))
    }
    document.querySelector('#landing')?.remove()
    wireCards(document.querySelector('#results'))
    history.replaceState(null, '', url)
  }, 300)
})
document.addEventListener('click', event => {
  const button = event.target.closest('.thumbnail')
  if (!button) return
  const detail = button.closest('.product-detail')
  detail.querySelector('.detail-visual img').src = button.querySelector('img').src
  detail.querySelectorAll('.thumbnail').forEach(item => item.setAttribute('aria-pressed', item === button))
})

if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) if (entry.isIntersecting) {
      entry.target.classList.add('bloom')
      observer.unobserve(entry.target)
    }
  })
  document.querySelectorAll('.product-card,main > section,#landing section').forEach(node => observer.observe(node))
}
const clock = document.querySelector('[data-end]')
if (clock) {
  function tick() {
    const left = Math.ceil(clock.dataset.end - Date.now()/1000)
    if (!clock.isConnected) return
    if (left <= 0) { clock.closest(".deal").textContent = "مهلت این پیشنهاد تمام شد." ; return }
    clock.textContent = [Math.floor(left/3600), Math.floor(left/60)%60, left%60]
      .map(value => String(value).padStart(2,'0')).join(':')
    setTimeout(tick,1000)
  }
  tick()
}
