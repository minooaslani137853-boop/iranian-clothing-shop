document.querySelectorAll('[data-option]').forEach(group => {
  const custom = group.querySelector('[name="' + group.dataset.option + '"]')
  const select = group.querySelector('select')
  const other = group.querySelector('input[value="__other__"]')
  const blend = group.querySelector('[data-blend]')
  function update() {
    const active = select ? select.value === '__other__' : other.checked
    custom.required = active
    if (!active) custom.value = ''
    if (blend) {
      const percent = blend.querySelector('input')
      blend.hidden = select.value !== blend.dataset.blend
      percent.disabled = blend.hidden
      percent.required = !blend.hidden
    }
  }
  custom.addEventListener('input', () => {
    if (select) select.value = custom.value ? '__other__' : ''
    else other.checked = Boolean(custom.value)
    update()
  })
  const picker = select || other
  picker.addEventListener('change', () => {
    update()
    if (custom.required) custom.focus()
  })
  update()
})
