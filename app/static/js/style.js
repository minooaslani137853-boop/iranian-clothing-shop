const styleForm = document.querySelector('#style-form')
styleForm.onsubmit = async event => {
  event.preventDefault()
  const question = new FormData(styleForm)
  const block = document.createElement('article')
  const reply = document.createElement('p')
  block.textContent = question.get('question')
  block.append(reply)
  document.querySelector('#answers').append(block)
  reply.textContent = 'در حال بررسی…'
  try {
    const r = await fetch('/style', {method:'POST', body:question})
    if (!r.ok) {
      reply.textContent = r.status === 429 ? 'یک دقیقه بعد تلاش کنید.' : 'سؤال و هر دو اندازه را بررسی کنید.'
      return
    }
    const data = await r.json()
    reply.textContent = data.mode + ' · ' + data.answer
    for (const item of data.items) {
      const link = document.createElement('a')
      link.href = item.url
      link.textContent = item.name
      block.append(link, document.createElement('br'))
    }
  } catch {
    reply.textContent = 'اتصال به فروشگاه برقرار نشد.'
  }
}
