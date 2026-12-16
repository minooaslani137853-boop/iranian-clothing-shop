if (document.querySelector('#refine')) setupListing()

function setupListing() {
  const find = selector => document.querySelector(selector)
  const selected = new Map()
  const bar = find('#compare-bar')
  const mobile = matchMedia('(max-width:760px)')
  let timer, pending

  function refreshComparison() {
    bar.hidden = !selected.size
    bar.firstElementChild.disabled = selected.size < 2
    bar.firstElementChild.textContent = 'مقایسه (' + selected.size.toLocaleString('fa') + ')'
    document.querySelectorAll('[data-compare]').forEach(box => {
      box.checked = selected.has(box.dataset.compare)
      box.disabled = !box.checked && selected.size >= 4
    })
  }
  bar.lastElementChild.onclick = () => {
    selected.clear()
    refreshComparison()
  }
  bar.firstElementChild.onclick = () => {
    const table = find('#comparison table')
    table.replaceChildren()
    ;['محصول','قیمت','جنس','سایزهای موجود'].forEach((label,i) => {
      const row = table.insertRow()
      row.insertCell().textContent = label
      for (const item of selected.values()) row.insertCell().textContent = item[i]
    })
    find('#comparison').showModal()
  }
  function decorate() {
    if (mobile.matches) document.querySelectorAll('.relations').forEach(group => {group.open = false})
    document.querySelectorAll('[data-dot]').forEach(dot => {
      dot.style.backgroundColor = '#' + (palette[dot.dataset.dot] || 'aaaaaa')
    })
    refreshComparison()
  }
  decorate()
  document.addEventListener('cardchange', refreshComparison)
  mobile.onchange = () => { find('.drawer').open = !mobile.matches }
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && mobile.matches) find('.drawer').open = false
  })

  function query() {
    const url = new URL('/products', location.href)
    for (const [key,value] of new FormData(find('#refine'))) {
      if (value) url.searchParams.set(key,value)
    }
    return url
  }

  async function update(url) {
    clearTimeout(timer)
    pending?.abort()
    const controller = pending = new AbortController()
    find('#results').setAttribute('aria-busy','true')
    try {
      const response = await fetch(url, {signal:controller.signal})
      const doc = new DOMParser().parseFromString(await response.text(),'text/html')
      const next = doc.querySelector('#catalog')
      if (controller.signal.aborted) return
      if (!next) throw Error()
      const focus = document.activeElement
      const drawer = next.querySelector('.drawer')
      drawer.open = find('.drawer').open
      const offset = find('.drawer').scrollTop
      const top = find('#catalog').getBoundingClientRect().top
      find('#landing')?.remove()
      find('#catalog').replaceWith(next)
      drawer.scrollTop = offset
      if (focus.id) document.getElementById(focus.id)?.focus({preventScroll:true})
      if (top < innerHeight) scrollBy({top:next.getBoundingClientRect().top-top,behavior:'instant'})
      wireCards(next)
      decorate()
      document.title = doc.title
      history.replaceState(null,'',url)
    } catch (error) {
      if (!controller.signal.aborted) location.assign(url)
    }
  }
  document.addEventListener('input', e => {
    const field = e.target
    if (field.dataset.bound) {
      const [low,high] = document.querySelectorAll('[data-bound]')
      if (+low.value > +high.value) field.value = field === low ? high.value : low.value
      find('#'+field.dataset.bound).value = field.value
    } else if (field.id === 'q') {
      pending?.abort()
      clearTimeout(timer)
      timer = setTimeout(() => update(query()),300)
    }
  })
  document.addEventListener('change', e => {
    const field = e.target
    if (field.dataset.compare) {
      if (field.checked) selected.set(field.dataset.compare, JSON.parse(field.dataset.row))
      else selected.delete(field.dataset.compare)
      refreshComparison()
    } else if (field.form === find('#refine') && field.id !== 'q') update(query())
  })
  document.addEventListener('click', e => {
    const field = e.target
    if (field.id === 'done') find('.drawer').open = false
    if (field.dataset.dot) {
      const color = find('#color')
      color.value = color.value === field.dataset.dot ? '' : field.dataset.dot
      update(query())
    }
    if (field.matches('[data-clear]')) {
      e.preventDefault()
      update(new URL(field.href))
    }
    if (field.dataset.remove) {
      const url = query()
      url.searchParams.delete(field.dataset.remove)
      update(url)
    }
    if (field.id === 'more') {
      const hidden = [...document.querySelectorAll('#results article[hidden]')]
      if (hidden.length) {
        hidden.slice(0,24).forEach(card => {card.hidden = false})
        const total = document.querySelectorAll('#results article').length
        const shown = total - Math.max(0,hidden.length-24)
        field.previousElementSibling.textContent = shown.toLocaleString('fa')+' از '+total.toLocaleString('fa')+' محصول'
        if (shown === total) field.remove()
      } else {
        const url = query()
        url.searchParams.set('page',field.dataset.page)
        update(url)
      }
    }
  })
}
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) if (entry.isIntersecting) {
      entry.target.classList.add('bloom')
      observer.unobserve(entry.target)
    }
  })
  document.querySelectorAll('.product-card,main > section,#landing section').forEach(node => observer.observe(node))
}
const clock = document.querySelector('[data-end]')
if (clock) {
  function tick() {
    const left = Math.ceil(clock.dataset.end - Date.now()/1000)
    if (!clock.isConnected) return
    if (left <= 0) { clock.closest(".deal").textContent = "مهلت این پیشنهاد تمام شد." ; return }
    clock.textContent = [Math.floor(left/3600), Math.floor(left/60)%60, left%60]
      .map(value => String(value).padStart(2,'0')).join(':')
    setTimeout(tick,1000)
  }
  tick()
}
