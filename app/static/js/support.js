const byId = id => document.getElementById(id)
const staff = byId('threads')
const form = byId('send')
let target = staff ? null : '/support'
let previous, revision = 0
async function exchange(data) {
  if (!target || (!staff && !byId('widget').open)) return
  const current = ++revision
  try {
    const r = await fetch(target, data ? {method:'POST',body:data} : {})
    if (!r.ok) throw Error()
    const chat = await r.json()
    if (current !== revision) return
    byId('chat-error').textContent = ''
    if (data) form.reset()
    const log = byId('messages')
    const snapshot = JSON.stringify(chat)
    if (snapshot !== previous) {
      previous = snapshot
      log.replaceChildren(...chat.messages.map(m => {
        const p = document.createElement('p')
        p.textContent = (m.staff ? 'پشتیبان · ' : 'مشتری · ') + m.body
        return p
      }))
      log.scrollTop = log.scrollHeight
    }
    byId('chat-status').textContent = (staff ? '#' + target.split('/').pop() : 'گفتگو') + (chat.closed ? ' بسته' : ' باز')
    form.hidden = chat.closed
    if (staff) byId('state').textContent = chat.closed ? 'بازگشایی' : 'بستن'
  } catch {
    byId('chat-error').textContent = 'ارتباط برقرار نشد. وضعیت گفتگو را بررسی کنید.'
  }
}
async function refresh() {
  if (byId('inbox')) {
    const threads = await (await fetch('/admin/threads')).json()
    const unread = threads.filter(t => t.unread).length
    byId('inbox').textContent = unread ? 'پیام جدید (' + unread + ')' : 'گفتگوها'
    if (staff) staff.replaceChildren(...threads.map(t => {
      const b = document.createElement('button')
      b.textContent = '#' + t.id + (t.unread ? ' • جدید' : '') + (t.closed ? ' بسته' : ' باز')
      b.onclick = () => {
        target = '/admin/threads/' + t.id
        form.reset()
        byId('conversation').hidden = false
        exchange()
      }
      return b
    }))
  }
  await exchange()
}
form.onsubmit = event => {
  event.preventDefault()
  exchange(new FormData(form)).then(refresh)
}
if (staff) {
  byId('conversation').hidden = true
  byId('state').onclick = () => {
    const data = new FormData(form)
    data.set('action', byId('state').textContent === 'بستن' ? 'close' : 'open')
    exchange(data).then(refresh)
  }
} else byId('widget').ontoggle = () => exchange()
refresh()
setInterval(refresh, 3000)
