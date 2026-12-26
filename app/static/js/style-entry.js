(() => {
  const form = document.querySelector('#style-entry')
  document.body.append(form)
  const field = form.querySelector('input')
  if (innerWidth < 480) field.placeholder = 'از دستیار پوشه بپرس…'
  form.onsubmit = event => {
    const question = field.value.trim()
    if (!question) return
    try {
      sessionStorage.setItem('poshe.pending',JSON.stringify({question,time:Date.now()}))
    } catch {
      event.preventDefault()
      field.setCustomValidity('برای نوشتن سؤال، دستیار را از آیکون کنار کادر باز کن.')
      field.reportValidity()
      field.oninput = () => field.setCustomValidity('')
      return
    }
    form.action = '/style#ask'
    field.value = ''
  }
})()
