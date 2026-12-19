const styleForm = document.querySelector('#style-form')
document.querySelectorAll('.prompts button').forEach(button => {
  button.onclick = () => {
    styleForm.elements.question.value = button.textContent
    styleForm.requestSubmit()
  }
})
styleForm.onsubmit = async event => {
  event.preventDefault()
  const question = new FormData(styleForm)
  const block = document.createElement('article')
  const reply = document.createElement('p')
  block.textContent = question.get('question') || question.get('tone') || 'انتخاب من'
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
    if (data.tracking) {
      const link = document.createElement('a')
      link.href = '/orders'
      link.textContent = 'دیدن سفارش‌های من'
      block.append(link)
    }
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
  } catch {
    reply.textContent = 'اتصال به فروشگاه برقرار نشد.'
  }
}
