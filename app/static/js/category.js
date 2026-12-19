const studio = document.getElementById('studio-form')
const rows = document.getElementById('variants')
const categoryField = studio.elements.category
const sizeField = studio.elements.size
const choices = [...categoryField.querySelectorAll('[data-sizes]')]
const custom = document.getElementById('custom-wrap')
const normalizeName = text => text.replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/[\s‌-]/g,'')
function setSizes(fill, changed = false) {
  custom.hidden = categoryField.value !== '__custom__'
  custom.querySelector('input').required = !custom.hidden
  const match = choices.find(o => o.value === categoryField.value)
  const sizes = match ? match.dataset.sizes.split(',').map(s => s.trim()) : []
  if (categoryField.value === 'اکسسوری') sizes.unshift(rows.dataset.free)
  if (sizes.length && (fill || (changed && match.dataset.configured && !sizes.includes(sizeField.value)))) {
    sizeField.value = sizes[0]
  }
}
let automatic = !categoryField.value
categoryField.addEventListener('input', () => {
  automatic = !categoryField.value
  setSizes(!sizeField.value || sizeField.value === rows.dataset.free, true)
})
studio.elements.namedItem('name').addEventListener('input', event => {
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
document.getElementById('color-options').replaceChildren(...Object.keys(palette).map(c=>new Option(c,c)))

let activeRow = rows.firstElementChild
let serial = Math.max(0,...Array.from(studio.querySelectorAll('[name=variant]'), field => Number(field.value)))
const part = (row, key) => row.querySelector('[data-part="'+key+'"]')
const sampleImage = document.getElementById('sample-image')
const output = (key, text) => document.getElementById('sample-'+key).textContent = text
function renderSample() {
  const fields = studio.elements
  const category = custom.hidden ? categoryField.value : fields.custom_category.value
  const color = part(activeRow,'color').value.trim()
  const stock = part(activeRow,'stock').value
  const price = part(activeRow,'price_toman').value
  output('meta', [fields.gender.value,category].filter(Boolean).join(' · '))
  output('title', fields.namedItem('name').value || 'نام محصول')
  const finalPrice = price - Math.floor(price * fields.discount_percent.value / 100)
  output('price', price ? finalPrice.toLocaleString('fa-IR')+' تومان' : 'قیمت محصول')
  output('color', [color,part(activeRow,'size').value].filter(Boolean).join(' · '))
  output('status', !fields.is_active.checked ? 'پیش‌نویس' : !stock ? '' : Number(stock)>0 ? stock+' عدد' : 'ناموجود')
  const first = activeRow.querySelector('.pending img')
  sampleImage.src = first?.src || '/outline.svg?category='+encodeURIComponent(category)
  sampleImage.style.backgroundColor = palette[color] ? '#'+palette[color]+'55' : ''
  const tabs = document.getElementById('sample-tabs')
  tabs.replaceChildren(...Array.from(rows.children, (row,index) => {
    const tab = document.createElement('button')
    tab.type = 'button'
    tab.textContent = [part(row,'color').value,part(row,'size').value].filter(Boolean).join(' · ') || 'ردیف '+(index+1)
    tab.setAttribute('aria-pressed', row === activeRow)
    tab.onclick = () => {activeRow = row; renderSample()}
    return tab
  }))
}
studio.oninput = event => {
  activeRow = event.target.closest('.variant') || activeRow
  renderSample()
}
document.getElementById('add-color').onclick = () => {
  const markup = document.getElementById('variant-template').innerHTML.replaceAll('INDEX',String(++serial))
  rows.insertAdjacentHTML('beforeend',markup)
  const next = rows.lastElementChild
  for (const key of ['price_toman','size']) part(next,key).value = part(activeRow,key).value
  activeRow = next
  part(next,'color').focus()
  renderSample()
}
function photoTile(key, src, alt) {
  const tile = document.createElement('div')
  tile.className = 'photo-tile'
  tile.dataset.key = key
  const img = document.createElement('img')
  img.src = src
  img.alt = alt
  tile.append(img)
  return tile
}

function updateGallery(row) {
  const gallery = row.querySelector('.pending')
  const name = row.querySelector('[type=file]').name + '_order'
  Array.from(gallery.children).forEach((tile, index) => {
    if (!tile.querySelector('.photo-controls')) {
      const field = document.createElement('input')
      field.type = 'hidden'
      field.name = name
      field.value = tile.dataset.key
      const position = document.createElement('span')
      position.className = 'photo-index'
      const actions = document.createElement('div')
      actions.className = 'photo-controls'
      for (const action of ['cover', 'earlier', 'later']) {
        const input = document.createElement('input')
        input.type = 'button'
        input.dataset.move = action
        actions.append(input)
      }
      if (tile.dataset.key.startsWith('new:')) {
        const remove = document.createElement('input')
        remove.type = 'button'
        remove.className = 'remove-photo'
        remove.value = '× حذف'
        tile.append(remove)
      }
      tile.append(field, position, actions)
    }
    const number = (index+1).toLocaleString('fa-IR')
    tile.querySelector('.photo-index').textContent = number
    tile.querySelector('.remove-photo')?.setAttribute('aria-label', 'حذف عکس ' + number)
    const [cover, earlier, later] = tile.querySelectorAll('[data-move]')
    cover.value = index ? 'انتخاب اصلی' : '✓ عکس اصلی'
    cover.disabled = earlier.disabled = index === 0
    later.disabled = index === gallery.children.length - 1
    earlier.value = 'قبل'
    later.value = 'بعد'
    for (const button of [cover, earlier, later]) {
      button.setAttribute('aria-label', button.value + '، عکس ' + number)
    }
  })
}

function removePendingPhoto(row, tile) {
  const input = row.querySelector('[type=file]')
  const index = Number(tile.dataset.key.slice(4))
  const remaining = new DataTransfer()
  Array.from(input.files).forEach((file, i) => {
    if (i !== index) remaining.items.add(file)
  })
  input.files = remaining.files
  const neighbor = tile.nextElementSibling || tile.previousElementSibling
  URL.revokeObjectURL(tile.querySelector('img').src)
  tile.remove()
  // Upload indices follow the file picker, independent of the visible cover order.
  row.querySelectorAll('.photo-tile[data-key^="new:"]').forEach(item => {
    const previous = Number(item.dataset.key.slice(4))
    if (previous > index) {
      item.dataset.key = 'new:' + (previous - 1)
      item.querySelector('input[type=hidden]').value = item.dataset.key
    }
  })
  activeRow = row
  updateGallery(row)
  renderSample()
  const focus = neighbor?.querySelector('.remove-photo') || input
  focus.focus({preventScroll:true})
}

function clearPhotos(row) {
  row.querySelectorAll('.photo-tile[data-key^="new:"]').forEach(tile => {
    URL.revokeObjectURL(tile.querySelector('img').src)
    tile.remove()
  })
}
rows.onchange = event => {
  if (event.target.type !== 'file') return
  activeRow = event.target.closest('.variant')
  clearPhotos(activeRow)
  Array.from(event.target.files).forEach((file, index) => {
    const tile = photoTile('new:'+index, URL.createObjectURL(file), file.name)
    activeRow.querySelector('.pending').append(tile)
  })
  updateGallery(activeRow)
  renderSample()
}
rows.onclick = event => {
  const row = event.target.closest('.variant')
  if (!row) return
  if (event.target.matches('.remove-photo')) {
    removePendingPhoto(row, event.target.closest('.photo-tile'))
    return
  }
  const move = event.target.dataset.move
  if (move) {
    const tile = event.target.closest('.photo-tile')
    if (move === 'cover') tile.parentNode.prepend(tile)
    if (move === 'earlier') tile.previousElementSibling.before(tile)
    if (move === 'later') tile.nextElementSibling.after(tile)
    activeRow = row
    updateGallery(row)
    renderSample()
    const focus = event.target.disabled ? tile.querySelector('[data-move]:enabled') : event.target
    focus?.focus({preventScroll:true})
    return
  }
  if (event.target.matches('.discard')) {
    clearPhotos(row)
    row.remove()
    activeRow = rows.firstElementChild
  } else if (event.target.matches('.inspect-row,.pending img')) activeRow = row
  else return
  renderSample()
  if (event.target.matches('.pending img')) sampleImage.src = event.target.src
  if (matchMedia('(max-width:800px)').matches) sampleImage.closest('aside').scrollIntoView({block:'center'})
}

function syncLocalPhoto() {
  const row = rows.firstElementChild
  const gallery = row.querySelector('.pending')
  if (gallery.querySelector('[data-key^="product-"]')) return
  const existing = gallery.querySelector('[data-key="local"]')
  const path = studio.elements.image_path.value.trim()
  if (path.startsWith('images/') && !path.includes('..') &&
      !path.startsWith('images/catalog/') && path !== 'images/cover.webp') {
    if (existing) existing.querySelector('img').src = '/static/'+path
    else gallery.prepend(photoTile('local', '/static/'+path, 'عکس محلی'))
  } else existing?.remove()
  updateGallery(row)
}
studio.elements.image_path.addEventListener('input', syncLocalPhoto)
syncLocalPhoto()
renderSample()
document.querySelectorAll('.photo-list form').forEach(form => {
  form.onsubmit = () => window.confirm('این عکس از گالری حذف شود؟ تغییرات ذخیره‌نشدهٔ فرم از دست می‌رود.')
})

function addSize(row, size = '') {
  const table = row.querySelector('.inventory')
  const tr = document.getElementById('size-template').content.firstElementChild.cloneNode(true)
  for (const field of tr.querySelectorAll('[name]')) field.name = table.dataset.prefix + field.name
  tr.querySelector('select').value = size
  table.tBodies[0].append(tr)
  return tr
}

function standardSizes(row) {
  const option = categoryField.selectedOptions[0]
  const free = rows.dataset.free
  const name = custom.hidden ? option.value : studio.elements.custom_category.value
  let defaults = rows.dataset.standard.split(',')
  if (option.dataset.configured) defaults = option.dataset.sizes.split(',')
  else if (/کفش|کتانی|شلوار|بوت|صندل/.test(name)) defaults = Array.from({length:11}, (_,i) => String(36+i))
  else if (name.includes('اکسسوری') || option.dataset.sizes === free) defaults = [free]
  const existing = new Set()
  const color = part(row,'color').value.trim()
  for (const saved of studio.querySelectorAll('.existing tr[data-color]')) {
    if (saved.dataset.color === color) existing.add(saved.dataset.size)
  }
  for (const other of rows.children) {
    if (part(other,'color').value.trim() !== color) continue
    for (const select of other.querySelectorAll('.inventory select')) existing.add(select.value)
  }
  const first = part(row,'size')
  if (!part(row,'stock').value && !defaults.includes(first.value)) first.value = ''
  for (const size of defaults) {
    if (existing.has(size)) continue
    const empty = row.querySelector('.inventory select:invalid')
    if (empty) empty.value = size
    else addSize(row, size)
  }
  if (!part(row,'stock').value) part(row,'stock').value = '0'
}

rows.addEventListener('click', event => {
  const button = event.target
  if (!button.matches('.add-size,.standard-sizes,.remove-size')) return
  activeRow = button.closest('.variant')
  if (button.matches('.remove-size')) button.closest('tr').remove()
  if (button.matches('.add-size')) addSize(activeRow).querySelector('select').focus()
  if (button.matches('.standard-sizes')) standardSizes(activeRow)
  renderSample()
})
