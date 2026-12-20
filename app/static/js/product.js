// Both quick view and the full page use delegated events after a variant swap.
function showColorGallery(link) {
  const section = link.closest('.product-detail')
  const gallery = JSON.parse(link.dataset.gallery || '[]')
  const visual = section.querySelector('.detail-visual img')
  visual.src = gallery[0] || link.dataset.photo
  const strip = section.querySelector('.thumbnails')
  strip.replaceChildren(...gallery.map((url,i) => {
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'thumbnail'
    button.setAttribute('aria-pressed', i === 0)
    const image = new Image(90)
    image.src = url
    image.alt = 'تصویر ' + (i+1)
    button.append(image)
    return button
  }))
  updateCount(section, 0)
}

function updateCount(section, index) {
  const count = section.querySelectorAll('.thumbnail').length
  const label = section.querySelector('.frame-number')
  label.hidden = count < 2
  label.textContent = [index+1, count].map(n => String(n).padStart(2,'0')).join(' / ')
}

function chooseFrame(button) {
  const section = button.closest('.product-detail')
  section.querySelector('.detail-visual img').src = button.querySelector('img').src
  const buttons = Array.from(section.querySelectorAll('.thumbnail'))
  buttons.forEach(el => el.setAttribute('aria-pressed', el === button))
  updateCount(section, buttons.indexOf(button))
  button.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'})
}

document.addEventListener('pointermove', event => {
  const frame = event.target.closest('.detail-visual')
  if (!frame || event.pointerType !== 'mouse') return
  const bounds = frame.getBoundingClientRect()
  const x = (event.clientX - bounds.left) / bounds.width
  const y = (event.clientY - bounds.top) / bounds.height
  frame.querySelector('img').style.transformOrigin = (x*100)+'% '+(y*100)+'%'
})

let swipe
document.addEventListener('touchstart', event => {
  const frame = event.target.closest('.detail-visual')
  swipe = frame && event.touches.length === 1 ? {frame, start:event.touches[0]} : null
}, {passive:true})
document.addEventListener('touchcancel', () => swipe = null)
document.addEventListener('touchend', event => {
  if (!swipe) return
  const {frame,start} = swipe
  swipe = null
  const dx = event.changedTouches[0].clientX - start.clientX
  const dy = event.changedTouches[0].clientY - start.clientY
  if (Math.abs(dx) < 40 || Math.abs(dy) >= Math.abs(dx)) return
  const buttons = Array.from(frame.parentElement.querySelectorAll('.thumbnail'))
  if (buttons.length < 2) return
  const index = buttons.findIndex(el => el.getAttribute('aria-pressed') === 'true')
  chooseFrame(buttons[(index + (dx < 0 ? 1 : -1) + buttons.length) % buttons.length])
}, {passive:true})

document.addEventListener('change', event => {
  const picker = event.target
  if (!picker.matches('.size-picker')) return
  const section = picker.closest('.product-detail')
  const link = Array.from(section.querySelectorAll('a.size-chip'))
    .find(el => el.pathname === '/products/' + picker.value)
  link?.click()
})

function prepareShare(panel, section) {
  const chosen = section.querySelector('.size-chip[aria-current]')
  const path = '/products/' + section.querySelector('[name=product_id]').value + '?choose=1'
  const link = chosen?.href || new URL(path, location.href).href
  panel.querySelector('input').value = link
  panel.querySelector('output').textContent = ''
  const encoded = encodeURIComponent(link)
  panel.querySelector('[data-channel=telegram]').href = 'https://t.me/share/url?url=' + encoded
  panel.querySelector('[data-channel=whatsapp]').href = 'https://wa.me/?text=' + encoded
}

document.addEventListener('click', async event => {
  const el = event.target.closest('button,a')
  if (!el) return
  if (el.matches('.thumbnail')) chooseFrame(el)
  if (el.matches('[data-popup]')) {
    const section = el.closest('.product-detail')
    const panel = section.querySelector('[data-panel="'+el.dataset.popup+'"]')
    if (el.dataset.popup === 'share') prepareShare(panel, section)
    panel.showModal()
  }
  if (el.matches('[data-close]')) el.closest('dialog').close()
  if (el.matches('[data-copy]')) {
    const panel = el.closest('dialog')
    const input = panel.querySelector('input')
    const status = panel.querySelector('output')
    try {
      await navigator.clipboard.writeText(input.value)
      status.textContent = 'لینک کپی شد.'
    } catch {
      input.select()
      status.textContent = document.execCommand('copy') ? 'لینک کپی شد.' : 'لینک انتخاب شد، آن را کپی کنید.'
    }
  }
  if (el.matches('[data-support]')) {
    event.preventDefault()
    el.closest('#preview')?.close()
    document.querySelector('#widget').open = true
    document.querySelector('#send [name=body]').focus({preventScroll:true})
  }
  if (el.matches('.delivery')) {
    event.preventDefault()
    const info = el.closest('.product-detail').querySelector(el.hash)
    info.open = true
    info.scrollIntoView({block:'center'})
  }
  if (el.matches('main .rating')) {
    event.preventDefault()
    document.querySelector('#reviews').scrollIntoView()
    history.replaceState(null, '', '#reviews')
  }
})

document.addEventListener('submit', async event => {
  const advisor = event.target
  if (!advisor.matches('.size-advisor')) return
  event.preventDefault()
  const result = advisor.querySelector('output')
  result.textContent = 'در حال بررسی…'
  try {
    const response = await fetch('/style', {method:'POST',body:new FormData(advisor)})
    if (!response.ok) throw Error()
    const data = await response.json()
    result.textContent = data.answer
    if (data.items.length) {
      const link = document.createElement('a')
      link.href = data.items[0].url
      link.textContent = ' ← ' + data.items[0].name
      result.append(link)
    }
  } catch {
    result.textContent = 'اندازه‌ها را بررسی کنید و کمی بعد دوباره تلاش کنید.'
  }
})

const cookieNote = document.querySelector('#cookie-note')
if (cookieNote) {
  try {
    cookieNote.hidden = localStorage.getItem('pooshe-cookie-notice') === '1'
  } catch { cookieNote.hidden = false }
  cookieNote.querySelector('button').onclick = () => {
    cookieNote.hidden = true
    try { localStorage.setItem('pooshe-cookie-notice','1') } catch { /* Private storage disabled. */ }
  }
}
