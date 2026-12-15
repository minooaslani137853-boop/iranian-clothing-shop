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
function wireCards(root) {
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
    if (img.dataset.next) img.onmouseenter = () => img.src = img.dataset.next
    img.onmouseleave = reset
    card.querySelectorAll('[data-tone]').forEach(link => {
      const color = palette[link.dataset.tone]
      if (color) {
        link.style.backgroundColor = '#' + color
        link.classList.add('dot')
      }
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
  const trigger = event.target.closest('.quick')
  if (!trigger) return
  const path = '/products/' + trigger.dataset.id
  const content = preview.querySelector('div')
  preview.showModal()
  content.textContent = 'در حال دریافت محصول…'
  const request = new AbortController()
  preview.addEventListener('close', () => request.abort(), {once:true})
  try {
    const response = await fetch(path, {signal:request.signal})
    const doc = new DOMParser().parseFromString(await response.text(), 'text/html')
    const section = doc.querySelector('.product-detail')
    if (!section) throw Error()
    section.querySelectorAll('.thumbnail').forEach(button => button.remove())
    const quantity = section.querySelector('#quantity')
    if (quantity) {
      quantity.id = 'preview-quantity'
      section.querySelector('label[for=quantity]').htmlFor = quantity.id
    }
    const link = document.createElement('a')
    link.href = path
    link.textContent = 'مشخصات کامل محصول ←'
    section.querySelector('article').append(link)
    content.replaceChildren(section)
  } catch {
    if (!request.signal.aborted) content.textContent = 'محصول در دسترس نیست.'
  }
})
