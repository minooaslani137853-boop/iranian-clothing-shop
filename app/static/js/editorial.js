const theme = document.querySelector('#theme')
function setTheme(dark) {
  document.documentElement.classList.toggle('dark', dark)
  theme.setAttribute('aria-checked', dark)
  theme.textContent = dark ? '☀' : '☾'
}
setTheme(localStorage.getItem('dark') === 'true')
theme.onclick = () => {
  setTheme(!document.documentElement.classList.contains('dark'))
  localStorage.setItem('dark', theme.getAttribute('aria-checked'))
}

const menu = document.querySelector('#menu')
const toggle = document.querySelector('#hamburger')
function closeMenus() {
  menu.classList.remove('open')
  toggle.setAttribute('aria-expanded', false)
  document.querySelectorAll('.mast details').forEach(d => d.open = false)
}
toggle.onclick = () => toggle.setAttribute('aria-expanded', menu.classList.toggle('open'))
document.addEventListener('click', e => {
  if (!e.target.closest('.mast') || e.target.closest('a')) closeMenus()
})
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMenus() })
if (matchMedia('(max-width:760px)').matches) document.querySelector('.drawer')?.removeAttribute('open')

const slides = [...document.querySelectorAll('.slide')]
const dots = [...document.querySelectorAll('.dots [aria-pressed]')]
const pause = document.querySelector('#pause')
if (slides.length) {
  let current = 0
  let stopped = matchMedia('(prefers-reduced-motion: reduce)').matches
  function show(index) {
    current = index
    slides.forEach((slide, i) => {
      slide.classList.toggle('active', i === index)
      slide.setAttribute('aria-hidden', i !== index)
      dots[i].setAttribute('aria-pressed', i === index)
    })
  }
  function playback() {
    pause.textContent = stopped ? '▷' : 'Ⅱ'
    pause.setAttribute('aria-label', stopped ? 'پخش اسلایدر' : 'توقف اسلایدر')
  }
  playback()
  pause.onclick = () => { stopped = !stopped; playback() }
  dots.forEach((dot, i) => dot.onclick = () => show(i))
  const interval = setInterval(() => {
    if (!pause.isConnected) clearInterval(interval)
    else if (!stopped && !document.hidden && !document.activeElement.closest('.copy')) show((current+1)%slides.length)
  }, 6500)
}

const palette = {
  مشکی:'111111', سفید:'ffffff', آبی:'437ab3', سبز:'428362', قرمز:'cc3333', کرم:'f1dfbc',
  سورمه‌ای:'192344', سرمه‌ای:'192344', بنفش:'7a489a', طوسی:'999999', صورتی:'f5aaba',
  زیتونی:'7a793e', آجری:'aa4b34', بژ:'d8c5aa', شیری:'fff7e8', زرد:'ffc700',
  نارنجی:'ed8135', عسلی:'be793b', گلبهی:'f8ae93', زرشکی:'892741', آلبالویی:'952244',
  خاکستری:'787878', فندقی:'9e6247', نسکافه‌ای:'be9a79', قهوه‌ای:'784937', یاسی:'ceb9ed',
  دودی:'53555c', خاکی:'afa082', نفتی:'19434d', آسمانی:'98cff2', خردلی:'cc9427',
  فیروزه‌ای:'40bfc0', طلایی:'d7ac49', مرواریدی:'ede6dc', رزگلد:'d19284', مرجانی:'ef785f', کنفی:'bbaa80'
}
function wireSwatches(root) {
  root.querySelectorAll('[data-tone]').forEach(link => {
    const color = palette[link.dataset.tone]
    if (color) link.style.backgroundColor = '#' + color
    if (color && link.hasAttribute('aria-current') && link.dataset.photo.startsWith('/outline.svg')) {
      const area = link.closest('.product-card, .product-detail')
      const visual = area.querySelector('.product-visual, .detail-visual img[src^="/outline"]')
      if (visual) visual.style.backgroundColor = '#' + color + '55'
    }
    if (link.dataset.texture) {
      link.style.backgroundImage = 'url(' + JSON.stringify(link.dataset.texture) + ')'
      if (link.dataset.texture !== link.dataset.photo) link.style.backgroundSize = 'cover'
    }
  })
}

function wireCards(root) {
  wireSwatches(root)
  root.querySelectorAll('.product-card').forEach(card => {
    const img = card.querySelector('img')
    const reset = () => {
      img.src = img.dataset.base
      img.style.backgroundColor = ''
    }
    img.onerror = () => {
      if (img.getAttribute('src') !== img.dataset.fallback) img.src = img.dataset.fallback
    }
    if (img.complete && !img.naturalWidth && img.currentSrc) img.onerror()
    // A stationary cursor over a newly loaded grid should leave the cover visible.
    if (img.dataset.next) img.onmousemove = () => {
      if (img.getAttribute("src") !== img.dataset.next) img.src = img.dataset.next
    }
    img.onmouseleave = reset
    card.querySelectorAll('[data-tone]').forEach(link => {
      const color = palette[link.dataset.tone]
      link.onmouseenter = link.onfocus = () => {
        img.src = link.dataset.photo
        if (color && link.dataset.photo === img.dataset.fallback) img.style.backgroundColor = '#' + color + '88'
      }
      link.onmouseleave = link.onblur = reset
    })
  })
}
wireCards(document)

// Reuse the actual server-rendered purchase form, including stock and CSRF.
const preview = document.querySelector('#preview')
preview.querySelector('button').onclick = () => preview.close()
preview.onclose = () => preview.querySelector('div').replaceChildren()
document.addEventListener('click', async event => {
  const step = event.target.dataset.step
  if (step) event.target.form.elements.quantity.stepUp(Number(step))
  const swatch = event.target.closest('[data-tone]')
  if (swatch && (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey)) return
  const card = swatch?.closest('.product-card')
  if (card) {
    event.preventDefault()
    return changeCard(card, swatch)
  }
  const choice = event.target.closest('.product-detail [data-tone], .variants a.size-chip')
  const trigger = choice || event.target.closest('.quick')
  if (!trigger || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
  event.preventDefault()
  const full = choice?.closest('main') && !preview.contains(choice)
  const url = new URL(choice ? choice.href : '/products/' + trigger.dataset.id + '?choose=1', location.href)
  if (swatch) {
    showColorGallery(choice)
    const current = choice.closest('.product-detail').querySelector('.size-chip[aria-current]')
    if (current) url.searchParams.set('size', current.dataset.size)
    else url.searchParams.set('choose', '1')
  }
  const content = full ? document.querySelector('main') : preview.querySelector('div')
  changes.get(content)?.abort()
  const request = new AbortController()
  changes.set(content, request)
  if (!full) {
    if (!preview.open) preview.showModal()
    if (!choice) content.textContent = 'در حال دریافت محصول…'
    preview.addEventListener('close', () => request.abort(), {once:true, signal:request.signal})
  }
  const buy = content.querySelector('.buy button')
  if (buy) buy.disabled = true
  try {
    const response = await fetch(url, {signal:request.signal})
    const doc = new DOMParser().parseFromString(await response.text(), 'text/html')
    const section = doc.querySelector('.product-detail')
    if (!response.ok || !section) throw Error()
    if (request.signal.aborted) return
    if (full) {
      wireCards(doc)
      content.replaceWith(doc.querySelector('main'))
      const multi = section.dataset.multi === '1'
      const query = section.querySelector('.size-chip[aria-current]') ? url.search : '?choose=1'
      history.replaceState(null, '', url.pathname + (multi ? query : ''))
    } else {
      const quantity = section.querySelector('#quantity')
      section.querySelector('#delivery').id = 'preview-delivery'
      section.querySelector('.delivery').href = '#preview-delivery'
      quantity.id = 'preview-quantity'
      section.querySelector('label[for=quantity]').htmlFor = quantity.id
      wireSwatches(section)
      const link = document.createElement('a')
      link.href = url
      link.textContent = 'مشخصات کامل محصول ←'
      section.querySelector('article').append(link)
      content.replaceChildren(section)
    }
    if (choice) section.querySelector(swatch ? '[data-tone][aria-current]' : '.size-chip[aria-current]')?.focus({preventScroll:true})
  } catch {
    if (request.signal.aborted) return
    if (full) location.assign(url)
    else content.textContent = 'محصول در دسترس نیست.'
  }
})

const changes = new WeakMap()
async function changeCard(card, swatch) {
  changes.get(card)?.abort()
  const controller = new AbortController()
  changes.set(card, controller)
  card.setAttribute('aria-busy', 'true')
  try {
    const url = new URL(swatch.href)
    url.searchParams.set('view', 'card')
    url.searchParams.set('shelf', card.dataset.shelf)
    const response = await fetch(url, {signal: controller.signal})
    const doc = new DOMParser().parseFromString(await response.text(), 'text/html')
    const replacement = doc.querySelector('.product-card')
    if (!response.ok || !replacement) throw Error()
    if (!card.isConnected || controller.signal.aborted) return
    wireCards(doc)
    const focused = card.contains(document.activeElement)
    card.replaceWith(replacement)
    document.dispatchEvent(new Event('cardchange'))
    if (focused) replacement.querySelector('[aria-current]')?.focus({preventScroll:true})
  } catch {
    if (!controller.signal.aborted) location.assign(swatch.href)
  }
}
