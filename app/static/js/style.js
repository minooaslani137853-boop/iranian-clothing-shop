(() => {
const styleForm = document.querySelector('#style-form')
const turns = []
let occasion = styleForm.elements.occasion?.value || ''
let askedOccasion = false
const logStyle = document.querySelector('#answers')
const clearStyle = document.querySelector('#clear-style')
function handoff() {
  const widget = document.querySelector('#widget')
  widget.open = true
  widget.querySelector('input[name=body]').focus()
  if (!logStyle.querySelector('a[href="/orders"]')) {
    const link = document.createElement('a')
    link.href = '/orders'
    link.textContent = 'دیدن سفارش‌های من'
    logStyle.append(link)
  }
}
document.querySelector('#track-order').onclick = handoff
const $ = selector => document.querySelector(selector)
const input = styleForm.elements.question
const thread = $('.thread')
const profile = $('#profile')
const drawer = $('#drawer')
const measure = $('#measure')
const picker = $('#picker')
const search = $('#picker input')
const choices = [...picker.querySelectorAll('.choice')]
const attachment = $('#attached')
const mobile = matchMedia('(max-width: 760px)')
const storageKey = 'pooshe.style.size'
const statusText = $('#measure small[role]')
let selected
let busy = false

const intro = $('.intro')
const toggle = $('#nav-toggle')
$('.studio-nav').append($('#theme'))
function collapse() { toggle.setAttribute('aria-expanded','false') }
toggle.onclick = () => toggle.setAttribute('aria-expanded', toggle.getAttribute('aria-expanded') !== 'true')
document.addEventListener('keydown', e => { if (e.key === 'Escape') collapse() })
document.addEventListener('click', e => { if (!toggle.contains(e.target)) collapse() })
function fitScreen() {
  const view = window.visualViewport
  $('.stylist').style.height = view.height + 'px'
  $('.stylist').style.top = view.offsetTop + 'px'
}
if (window.visualViewport) {
  visualViewport.addEventListener('resize', fitScreen)
  visualViewport.addEventListener('scroll', fitScreen)
  fitScreen()
}
function showSize() {
  drawer.showModal()
  measure.elements.height.focus()
}
$('#profile-open').onclick = showSize
$('#profile button.mobile').onclick = () => drawer.close()
try {
  const saved = JSON.parse(localStorage.getItem(storageKey))
  if (saved) for (const field of ['height','weight','fit']) measure.elements[field].value = saved[field]
} catch { statusText.textContent = 'خواندن اندازه‌ها ممکن نبود.' }

function validSize() {
  const {height, weight} = measure.elements
  height.required = !!weight.value
  weight.required = !!height.value
  if (measure.checkValidity()) return true
  showSize()
  measure.reportValidity()
  return false
}
measure.oninput = () => {
  statusText.textContent = ''
  measure.elements.height.required = measure.elements.weight.required = false
}
measure.onsubmit = event => {
  event.preventDefault()
  if (!validSize()) return
  try {
    localStorage.setItem(storageKey, JSON.stringify(Object.fromEntries(new FormData(measure))))
    statusText.textContent = 'ذخیره شد'
    drawer.close()
    input.focus()
  } catch { statusText.textContent = 'ذخیره در مرورگر ممکن نشد.' }
}
$('#forget-size').onclick = () => {
  measure.reset()
  measure.oninput()
  try { localStorage.removeItem(storageKey) }
  catch { statusText.textContent = 'حذف اندازه‌ها ممکن نشد.' }
}
function attach(choice) {
  selected = choice
  attachment.hidden = !choice
  attachment.textContent = choice ? choice.textContent.trim() + '　×' : ''
  picker.close()
  input.focus()
}
attachment.onclick = () => attach(null)
$('#attach').onclick = () => {
  search.value = ''
  search.oninput()
  picker.showModal()
}
search.onkeydown = event => {
  if (event.key === 'Escape') {
    event.preventDefault()
    picker.close()
  }
}
search.oninput = () => {
  for (const option of choices) option.hidden = !option.textContent.includes(search.value.trim())
  $('#picker p').textContent = choices.some(c => !c.hidden) ? '' : 'محصولی پیدا نشد.'
}
for (const choice of choices) choice.onclick = () => attach(choice)
clearStyle.onclick = () => {
  intro.hidden = false
  input.placeholder = 'لباسی که تو ذهنته رو توصیف کن…'
  turns.length = 0
  occasion = ''
  askedOccasion = false
  logStyle.replaceChildren()
  styleForm.reset()
  styleForm.elements.selection.value = ""
  attach(null)
  thread.scrollTop = 0
}
for (const chip of document.querySelectorAll('.prompts button')) {
  chip.onclick = () => {
    input.value = chip.textContent === 'هدیه' ? 'برای هدیه چه لباسی پیشنهاد می‌کنی؟' : chip.textContent
    if (input.value.includes('سایز') && !measure.elements.height.value) return showSize()
    styleForm.requestSubmit()
  }
}

function node(tag, value) {
  const element = document.createElement(tag)
  element.textContent = value
  return element
}

// Build a small Markdown subset exclusively from text nodes.
function formatReply(target, text) {
  target.replaceChildren()
  let list
  for (const line of text.split('\n')) {
    const clean = line.trim().replace(/^#+\s*/, '')
    const marker = clean.match(/^(?:[-*•]|[\d۰-۹]+[.)])\s+/)
    const row = node(marker ? 'li' : 'p', '')
    if (marker) {
      const tag = /\d|[۰-۹]/.test(marker[0]) ? 'ol' : 'ul'
      if (list?.localName !== tag) {
        list = node(tag, '')
        target.append(list)
      }
      list.append(row)
    } else {
      list = null
      if (!clean) continue
      target.append(row)
    }
    clean.slice(marker?.[0].length || 0).split('**').forEach((part, index) => {
      row.append(index % 2 ? node('strong', part) : part.replace(/\*$/, ''))
    })
  }
}
function productCard(item, sized) {
  const card = $('#product-template').content.firstElementChild.cloneNode(true)
  const image = card.querySelector('img')
  image.decoding = 'async'
  image.onerror = () => {
    image.onerror = null
    image.src = '/outline.svg'
  }
  image.src = item.photo
  card.querySelector('strong').textContent = item.name
  card.querySelector('b').textContent = item.price.toLocaleString('fa') + ' تومان'
  card.querySelector('small').textContent = [item.match, sized && item.size && 'سایز پیشنهادی ' + item.size].filter(Boolean).join(' · ')
  card.querySelector('a').href = item.url
  const fields = card.querySelector('form').elements
  fields.product_id.value = item.id
  fields.size.value = item.size
  fields.color.value = item.color
  const model = choices.find(c => c.dataset.id === String(item.id))?.dataset.model
  const colors = new Set(choices.filter(c => c.dataset.model === model).map(c => c.dataset.color))
  for (const color of colors) {
    if (!color) continue
    const dot = node('span', '')
    dot.title = color
    dot.setAttribute('role','img')
    dot.setAttribute('aria-label',color)
    if (typeof palette !== 'undefined' && palette[color]) dot.style.backgroundColor = '#' + palette[color]
    card.querySelector('.colors').append(dot)
  }
  const choice = choices.find(c => c.dataset.id === String(item.id))
  card.querySelector('img').alt = item.name
  card.querySelector('.refine').onclick = () => attach(choice)
  const keep = card.querySelector('.keep')
  keep.dataset.save = item.id
  keep.setAttribute('aria-pressed',String(choice?.dataset.saved === '1'))
  keep.onclick = async () => {
    const buttons = [...logStyle.querySelectorAll('.keep')].filter(b => b.dataset.save === keep.dataset.save)
    buttons.forEach(b => b.disabled = true)
    try {
      const body = new URLSearchParams({csrf_token:styleForm.elements.csrf_token.value})
      const response = await fetch('/products/' + item.id + '/save',{method:'POST',body})
      if (!response.ok || !response.redirected) throw Error()
      const saved = keep.getAttribute('aria-pressed') !== 'true'
      if (choice) choice.dataset.saved = saved ? '1' : '0'
      buttons.forEach(b => b.setAttribute('aria-pressed',String(saved)))
    } catch {
      keep.title = 'ذخیره نشد، دوباره تلاش کن'
      keep.after(node('small',keep.title))
    } finally { buttons.forEach(b => b.disabled = false) }
  }
  return card
}

for (const tile of document.querySelectorAll('[data-pick]')) {
  tile.onclick = () => attach(choices.find(c => c.dataset.id === tile.dataset.pick))
}
if ($('#browse')) $('#browse').onclick = () => $('#attach').click()

function showFeedback(block, ask) {
  if (ask && !askedOccasion && !occasion && !turns.length) {
    askedOccasion = true
    offerOccasions(block)
  }
  const feedback = $('#feedback').content.firstElementChild.cloneNode(true)
  for (const button of feedback.children) button.onclick = () => {
    input.value = button.title
    input.focus()
  }
  block.append(feedback)
}

function offerOccasions(block) {
  const form = node('form','برای کجا می‌خوای بپوشیش؟')
  form.className = 'refinement'
  const options = node('div','')
  const submit = node('button','ادامه')
  submit.type = 'submit'
  submit.disabled = true
  options.className = 'options'
  for (const label of ['استفاده روزمره','مهمانی','محل کار','سفر']) {
    const button = node('button',label)
    button.type = 'button'
    button.setAttribute('aria-pressed','false')
    button.onclick = () => {
      for (const other of options.children) other.setAttribute('aria-pressed',String(other === button))
      submit.disabled = false
    }
    options.append(button)
  }
  form.append(options,submit)
  form.onsubmit = e => {
    e.preventDefault()
    if (busy) return
    const occasion = options.querySelector('[aria-pressed=true]').textContent
    input.value = occasion
    styleForm.requestSubmit()
  }
  block.append(form)
}

styleForm.onsubmit = event => {
  event.preventDefault()
  if (busy || !validSize()) return
  if (event.submitter?.name === 'choice') input.value = event.submitter.value
  const data = new FormData(styleForm)
  data.set('question', input.value.trim())
  for (const [key,value] of new FormData(measure)) data.set(key,value)
  if (selected) data.set('focus', selected.dataset.id)
  data.set('history', JSON.stringify(turns))
  data.set('occasion', occasion)
  const prompt = input.value.trim() || (data.get('height') ? 'انتخاب سایز' : 'ست رنگ')
  if (!input.value.trim() && !selected && !data.get('height')) {
    input.setCustomValidity('سؤالت را بنویس یا محصولی پیوست کن.')
    input.reportValidity()
    input.setCustomValidity('')
    return
  }
  const bubble = node('div', [selected?.textContent.trim(), prompt].filter(Boolean).join(' · '))
  bubble.className = 'my-message'
  const block = node('article','')
  logStyle.querySelector('.refinement, .style-choices')?.remove()
  intro.hidden = true
  input.placeholder = 'پیشنهادها رو دقیق‌تر کن…'
  logStyle.append(bubble,block)
  input.value = ''
  send(data, prompt, block)
}

async function send(question, prompt, block) {
  if (busy) return
  busy = true
  const controls = document.querySelectorAll('.prompts button, .write button, #clear-style, .retry, #style-form input')
  controls.forEach(c => c.disabled = true)
  const reply = node('div','در حال نوشتن...')
  reply.className = 'typing'
  reply.setAttribute('aria-busy','true')
  block.replaceChildren(reply)
  thread.scrollTop = thread.scrollHeight
  function retry(message) {
    reply.removeAttribute('aria-busy')
    reply.textContent = message
    block.append(retryButton())
  }
  function retryButton() {
    const button = node('button','تلاش دوباره')
    button.className = 'retry'
    button.onclick = () => send(question,prompt,block)
    return button
  }
  try {
    const response = await fetch('/style', {
      method:'POST', headers:{Accept:'application/json'}, body:question, signal:AbortSignal.timeout(45000)
    })
    if (!response.ok) {
      if (response.status === 400) {
        input.value = question.get('question')
        reply.textContent = 'لطفاً سؤال و اندازه‌ها را بررسی کن.'
        const edit = node('button','تلاش دوباره')
        edit.className = 'retry'
        edit.onclick = () => styleForm.requestSubmit()
        block.append(edit)
        return
      }
      return retry(response.status === 429 ? 'یک دقیقه بعد تلاش کن.' : 'فعلاً پاسخ نگرفتم.')
    }
    const data = await response.json()
    reply.className = 'answer'
    if (data.mode.includes('هوش مصنوعی')) block.prepend(node('small',data.mode))
    formatReply(reply,data.answer)
    reply.removeAttribute('aria-busy')
    if (data.tracking) return handoff()
    if (data.items.length) {
      const rail = node('div','')
      rail.className = 'products-rail'
      rail.tabIndex = 0
      for (const item of data.items) rail.append(productCard(item, question.get('height') && prompt.includes('سایز')))
      const heading = node('div','انتخاب‌های پوشه')
      heading.className = 'selection-title'
      const all = node('a','همهٔ محصولات ‹')
      all.href = '/products'
      heading.append(all)
      block.append(heading,rail)
    }
    if (data.looks) {
      const doc = new DOMParser().parseFromString(data.looks,'text/html')
      block.append(doc.querySelector('.looks'))
    }
    occasion = data.occasion || occasion
    styleForm.elements.selection.value = JSON.stringify(data.selection || {})
    if (data.choices?.length && !block.nextElementSibling) {
      const options = node('div', '')
      options.className = 'options style-choices'
      options.setAttribute('role', 'group')
      options.setAttribute('aria-label', 'انتخاب مدل')
      for (const label of data.choices) {
        const button = node('button', label)
        button.type = 'submit'
        button.setAttribute('form', styleForm.id)
        button.name = 'choice'
        button.value = label
        button.className = 'button-quiet'
        options.append(button)
      }
      block.append(options)
    } else if (!block.nextElementSibling) {
      showFeedback(block, data.ask_occasion ?? (data.items.length > 0))
    }
    if (data.mode.includes('در دسترس نیست')) {
      const notice = node('small','مدل در دسترس نیست. پیشنهاد فروشگاه را می‌بینی.')
      block.append(notice, retryButton())
    } else {
      turns.push((prompt + ' — ' + data.items.map(i => i.name).join('، ') + ' — ' + data.answer).slice(0,850))
      if (turns.length > 3) turns.shift()
    }
    thread.scrollTop += block.previousElementSibling.getBoundingClientRect().top - thread.getBoundingClientRect().top - 112
  } catch {
    retry('اتصال به فروشگاه برقرار نشد.')
  } finally {
    reply.className = 'answer'
    controls.forEach(c => c.disabled = false)
    busy = false
    if (document.activeElement === document.body && !mobile.matches) input.focus({preventScroll:true})
  }
}
// Enhance a native form response in place, without sending the question twice.
const initial = logStyle.querySelector('article')
if (initial) {
  const previous = styleForm.elements.history
  if (previous) {
    turns.push(...JSON.parse(previous.value))
    previous.remove()
  }
  input.placeholder = 'پیشنهادها رو دقیق‌تر کن…'
  const rail = initial.querySelector('[data-items]')
  if (rail) {
    rail.replaceChildren(...JSON.parse(rail.dataset.items).map(item => productCard(item, false)))
    delete rail.dataset.items
  }
  if (initial.previousElementSibling && !initial.querySelector('.style-choices')) showFeedback(initial, false)
} else if (location.hash === '#ask') {
  // Consume once. Questions must not appear in URLs or server access logs.
  history.replaceState(null,'',location.pathname)
  try {
    const pending = JSON.parse(sessionStorage.getItem('poshe.pending'))
    sessionStorage.removeItem('poshe.pending')
    if (pending && Date.now() - pending.time < 60000) {
      input.value = pending.question
      styleForm.requestSubmit()
    }
  } catch { input.focus() }
}
})()
