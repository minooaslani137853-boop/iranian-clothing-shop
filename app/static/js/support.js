(() => {
  const byId = id => document.getElementById(id)
  const staff = byId('threads')
  const widget = byId('widget')
  const form = byId('send')
  const body = form.elements.body
  const photo = form.elements.photo
  const log = byId('messages')
  const error = byId('chat-error')
  const smile = byId('support-smile')
  const picker = byId('support-emojis')
  const preview = byId('support-preview')
  const submit = form.querySelector('[type=submit]')
  const clock = new Intl.DateTimeFormat('fa-IR', {hour:'2-digit', minute:'2-digit', hour12:false})
  let target = staff ? null : '/support'
  let previous, revision = 0, sending = false, loading = false

  function togglePicker(open) {
    picker.hidden = !open
    smile.setAttribute('aria-expanded', String(open))
    if (open) log.scrollTop = log.scrollHeight
  }
  function update() {
    const file = photo.files[0]
    preview.hidden = !file
    preview.querySelector('span').textContent = file ? file.name : ''
    submit.hidden = !body.value.trim() && !file
  }
  function reset() {
    form.reset()
    togglePicker(false)
    error.textContent = ''
    update()
  }
  for (const emoji of ['😊','😍','🥰','😄','😂','🙂','👍','👌','🙏','👏','🤝','❤️','🌹','🌷','💕','✨','😔','😅']) {
    const b = document.createElement('button')
    b.type = 'button'
    b.textContent = emoji
    b.onclick = () => {
      const { selectionStart: start, selectionEnd: end } = body
      if (body.value.length + emoji.length - (end - start) <= body.maxLength) {
        body.setRangeText(emoji, start, end, 'end')
      }
      togglePicker(false)
      body.focus({preventScroll:true})
      update()
    }
    picker.append(b)
  }
  smile.onclick = () => togglePicker(picker.hidden)
  body.onfocus = () => togglePicker(false)
  body.oninput = update
  byId('support-clip').onclick = () => {
    togglePicker(false)
    photo.click()
  }
  photo.onchange = () => {
    const file = photo.files[0]
    error.textContent = ''
    if (file && (file.size > 4 * 1024 * 1024 || !['image/jpeg','image/webp','image/png'].includes(file.type))) {
      photo.value = ''
      error.textContent = 'عکس JPG، PNG یا WebP تا ۴ مگابایت انتخاب کن.'
    }
    update()
  }
  preview.querySelector('button').onclick = () => {
    photo.value = ''
    update()
  }
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return
    if (!picker.hidden) {
      togglePicker(false)
      smile.focus()
    } else if (widget?.open) {
      widget.open = false
      widget.querySelector('summary').focus({preventScroll:true})
    }
  })
  function bubble(m) {
    const p = document.createElement('p')
    p.className = 'bubble' + (m.staff === Boolean(staff) ? ' mine' : '')
    p.setAttribute('aria-label', m.staff ? 'پشتیبانی پوشه' : 'مشتری')
    if (m.photo) {
      const a = document.createElement('a')
      a.href = m.photo
      a.target = '_blank'
      a.rel = 'noopener noreferrer'
      const img = document.createElement('img')
      img.alt = 'عکس پیوست'
      img.src = m.photo
      img.onload = () => { if (p === log.lastElementChild) log.scrollTop = log.scrollHeight }
      a.append(img)
      p.append(a)
    }
    if (m.body) {
      const span = document.createElement('span')
      span.dir = 'auto'
      span.textContent = m.body
      p.append(span)
    }
    const time = document.createElement('time')
    time.dateTime = m.sent + 'Z'
    time.textContent = clock.format(new Date(time.dateTime))
    p.append(time)
    return p
  }

  async function exchange(data) {
    if (!target || (!staff && !widget.open) || sending) return
    if (!data && loading) return
    loading = true
    const current = ++revision
    if (data) {
      sending = true
      body.readOnly = true
      for (const control of form.querySelectorAll('button')) control.disabled = true
    }
    try {
      const r = await fetch(target, data ? {method:'POST',body:data} : {})
      if (current !== revision) return
      if (!r.ok) {
        error.textContent = ({
          409: 'گفتگو بسته شده است.',
          413: 'عکس کوچک‌تری انتخاب کن. حداکثر ۴ مگابایت و ۱۲ مگاپیکسل.',
          415: 'فایل قابل خواندن نیست. عکس JPG، PNG یا WebP انتخاب کن.',
          429: 'لطفاً کمی صبر کن و دوباره پیام بفرست.'
        })[r.status] || 'ارتباط برقرار نشد. دوباره تلاش کن.'
        return
      }
      const chat = await r.json()
      if (current !== revision) return
      if (data && !data.has('action')) reset()
      if (error.textContent === 'ارتباط برقرار نشد. دوباره تلاش کن.' && !body.value && !photo.files.length) error.textContent = ''
      // Append only new messages. Polling should not reload photos or move someone reading earlier replies.
      const last = chat.messages.at(-1)?.id
      const key = [target, last, chat.messages.length, chat.closed].join(':')
      if (key !== previous) {
        const atEnd = log.scrollHeight - log.clientHeight - log.scrollTop < 50
        if (log.childElementCount && log.dataset.last !== String(chat.messages[log.childElementCount - 1]?.id)) {
          log.replaceChildren()
        }
        log.append(...chat.messages.slice(log.childElementCount).map(bubble))
        log.dataset.last = String(last)
        if (atEnd || data || !previous) log.scrollTop = log.scrollHeight
        previous = key
      }
      byId('chat-status').textContent = staff
        ? '#' + target.split('/').pop() + (chat.closed ? ' بسته' : ' باز')
        : (chat.closed ? 'این گفتگو بسته شده است' : 'پاسخگوی سؤالات شما هستیم')
      form.hidden = chat.closed
      if (staff) byId('state').textContent = chat.closed ? 'بازگشایی' : 'بستن'
    } catch {
      if (current === revision) error.textContent = 'ارتباط برقرار نشد. دوباره تلاش کن.'
    } finally {
      if (current === revision) loading = false
      if (data) {
        sending = false
        body.readOnly = false
        for (const control of form.querySelectorAll('button')) control.disabled = false
      }
    }
  }
  async function refresh() {
    if (document.hidden) return
    if (byId('inbox')) {
      try {
        const threads = await (await fetch('/admin/threads')).json()
        const unread = threads.filter(t => t.unread).length
        byId('inbox').textContent = unread ? 'پیام جدید (' + unread + ')' : 'گفتگوها'
        if (staff) staff.replaceChildren(...threads.map(t => {
          const b = document.createElement('button')
          b.textContent = '#' + t.id + (t.unread ? ' • جدید' : '') + (t.closed ? ' بسته' : ' باز')
          b.onclick = () => {
            if (sending) return
            loading = false
            target = '/admin/threads/' + t.id
            reset()
            previous = null
            log.replaceChildren()
            byId('conversation').hidden = false
            exchange()
          }
          return b
        }))
      } catch {
        if (staff) error.textContent = 'دریافت گفتگوها ممکن نشد.'
      }
    }
    await exchange()
  }
  form.onsubmit = event => {
    event.preventDefault()
    if (submit.hidden || sending) return
    const data = new FormData(form)
    if (!photo.files.length) data.delete('photo')
    exchange(data).then(() => { if (staff) refresh() })
  }
  if (staff) {
    byId('conversation').hidden = true
    byId('state').onclick = () => {
      const data = new FormData()
      data.set('csrf_token', form.elements.csrf_token.value)
      data.set('action', byId('state').textContent === 'بستن' ? 'close' : 'open')
      exchange(data).then(refresh)
    }
  } else {
    widget.ontoggle = () => {
      togglePicker(false)
      if (widget.open) {
        log.scrollTop = log.scrollHeight
        exchange()
      }
    }
  }
  update()
  refresh()
  setInterval(refresh, 3000)
})()
