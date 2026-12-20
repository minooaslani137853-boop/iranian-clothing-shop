const styleForm = document.querySelector('#style-form')
const turns = []
const logStyle = document.querySelector('#answers')
const clearStyle = document.querySelector('#clear-style')
const controls = document.querySelectorAll('.prompts button, #style-form button, #clear-style')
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
clearStyle.onclick = () => {
  turns.length = 0
  logStyle.replaceChildren()
  styleForm.reset()
  clearStyle.hidden = true
  styleForm.elements.question.focus()
}
document.querySelectorAll('.prompts button').forEach(button => {
  button.onclick = () => {
    styleForm.elements.question.value = button.textContent
    styleForm.requestSubmit()
  }
})
styleForm.onsubmit = async event => {
  event.preventDefault()
  const question = new FormData(styleForm)
  if (clearStyle.disabled) return
  const input = styleForm.elements.question
  const prompt = input.value.trim() || question.get('tone') || 'انتخاب من'
  question.set('history', JSON.stringify(turns))
  controls.forEach(b => b.disabled = true)
  clearStyle.hidden = false
  const block = document.createElement('article')
  const reply = document.createElement('p')
  const bubble = document.createElement('div')
  bubble.className = 'my-message'
  bubble.textContent = prompt
  logStyle.append(bubble)
  block.append(reply)
  document.querySelector('#answers').append(block)
  reply.textContent = 'در حال نوشتن...'
  block.scrollIntoView({block:'nearest'})
  try {
    const [r] = await Promise.all([
      fetch('/style', {method:'POST', body:question}),
      new Promise(resolve => setTimeout(resolve,350))
    ])
    if (!r.ok) {
      reply.textContent = r.status === 429 ? 'یک دقیقه بعد تلاش کنید.' : 'سؤال و هر دو اندازه را بررسی کنید.'
      return
    }
    const data = await r.json()
    reply.textContent = data.mode + ' · ' + data.answer
    if (input.value === question.get('question')) input.value = ''
    if (data.tracking) return handoff()
    turns.push((prompt + ' — ' + data.items.map(i => i.name).join('، ') + ' — ' + data.answer).slice(0, 850))
    if (turns.length > 3) turns.shift()
    for (const item of data.items) {
      const link = document.createElement('a')
      const img = document.createElement('img')
      img.src = item.photo
      img.alt = ''
      link.className = 'style-match'
      link.href = item.url
      link.append(img, [item.match,item.name,item.price.toLocaleString('fa')+' تومان'].filter(Boolean).join(' · '))
      block.append(link)
    }
    if (data.looks) {
      const doc = new DOMParser().parseFromString(data.looks,'text/html')
      block.append(doc.querySelector('.looks'))
    }
    block.scrollIntoView({block:'nearest'})
  } catch {
    reply.textContent = 'اتصال به فروشگاه برقرار نشد.'
  } finally {
    controls.forEach(b => b.disabled = false)
  }
}
