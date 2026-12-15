const categoryField = document.querySelector('#category')
const sizeField = document.querySelector('#size')
const choices = [...document.querySelectorAll('#category-options option')]
const normalizeName = text => text.replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/[\s‌-]/g,'')
function setSizes(fill) {
  const match = choices.find(o => o.value === categoryField.value)
  const sizes = match ? match.dataset.sizes.split(',').map(s => s.trim()) : []
  document.querySelector('#size-options').replaceChildren(...sizes.map(s => new Option(s,s)))
  if (fill && sizes.length) sizeField.value = sizes[0]
}
let automatic = !categoryField.value
categoryField.addEventListener('input', () => {
  automatic = !categoryField.value
  setSizes(true)
})
document.querySelector('#name').addEventListener('input', event => {
  const name = normalizeName(event.target.value)
  const match = choices.filter(o => o.value.split(' و ').some(word => name.includes(normalizeName(word)))
    || (o.value==='اکسسوری' && /دستبند|گردنبند|گوشواره/.test(name)))
    .sort((a,b) => b.value.length - a.value.length)[0]
  document.querySelector('#suggestion').textContent = match ? 'دسته پیشنهادی · '+match.value : ''
  if (automatic && match && match.value !== categoryField.value) {
    categoryField.value = match.value
    setSizes(true)
  }
})
setSizes(false)

const photos = document.getElementById('photos')
const pending = document.getElementById('pending')
photos.addEventListener('change', () => {
  pending.querySelectorAll('img').forEach(img => URL.revokeObjectURL(img.src))
  pending.replaceChildren()
  for (const file of photos.files) {
    const img = document.createElement('img')
    img.alt = file.name
    img.src = URL.createObjectURL(file)
    pending.append(img)
  }
})
document.querySelectorAll('.photo-list form').forEach(form => {
  form.onsubmit = () => window.confirm('این عکس از گالری حذف شود؟ تغییرات ذخیره‌نشدهٔ فرم از دست می‌رود.')
})
