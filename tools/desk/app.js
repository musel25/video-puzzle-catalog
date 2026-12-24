const $ = selector => document.querySelector(selector)
const labels = {in_production:'In production',review:'Review',shortlist:'Shortlist',inbox:'Inbox',reserve:'Reserve',existing_pilot:'Pilot',excluded:'Excluded',published:'Published'}
const pilot = 'tilted-square'
let rows = [], current, dirty = false
for (const [key,label] of Object.entries(labels)) {
  $('#filter').add(new Option(label,key))
  if (key !== 'published') $('#stage').add(new Option(label,key))
}
async function request(path,data) {
  const response = await fetch(path,data ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)} : {})
  if (response.status === 401) {
    $('#login').hidden = false
    $('#browse').hidden = $('main').hidden = $('#add').hidden = $('#logout').hidden = true
    $('dialog').close()
    if (path === '/api/login') throw Error('Check your Studio password.')
    return null
  }
  if (!response.ok) throw Error('Could not save or load. Check the source for duplicates and try again.')
  return response.json()
}
function run(fn) {
  return async e => {
    e?.preventDefault()
    $('#error').textContent = $('dialog p').textContent = ''
    try { await fn(e) } catch (err) {
      if (e?.target === $("#edit")) { $("#saved").textContent = "Save failed. Check your connection and try again."; $("#saved").className = "failed"; return }
      $($('dialog').open ? 'dialog p' : '#error').textContent = err.message
    }
  }
}
function list() {
  const term = $('#search').value.trim().toLowerCase()
  const hits = rows.filter(r => (!$('#filter').value || r.status === $('#filter').value)
    && [r.title,r.puzzle,r.source?.credit,r.source?.archive,r.notes].join(' ').toLowerCase().includes(term))
  $('#total').textContent = hits.length + ' / ' + rows.length
  $('nav').replaceChildren()
  if (!hits.length) $('nav').textContent = 'No matches. Try another search.'
  for (const r of hits) {
    const button = document.createElement('button')
    button.textContent = r.title
    const meta = document.createElement('small')
    meta.textContent = [labels[r.status],r.rating && r.rating + '/5',r.source?.archive].filter(Boolean).join(' · ')
    button.append(meta)
    button.setAttribute('aria-current',String(current?.id === r.id))
    button.onclick = () => {
      if (dirty && !confirm('Discard unsaved changes?')) return
      show(r)
      if (matchMedia("(max-width:740px)").matches) { toggleLibrary(false); $("#browse").focus(); return }
      $('nav [aria-current=true]').focus({preventScroll:true})
    }
    $('nav').append(button)
  }
}
function show(r) {
  if (!r) { list(); $("article").hidden = true; return }
  current = r
  $("#saved").className = ""
  $("#slide").value = 2; $("#slide").oninput()
  $("#area").hidden = r.id !== pilot
  dirty = false
  list()
  $('article').hidden = !r
  $('#category').textContent = [labels[r.status],r.difficulty,r.coverage.replaceAll('_',' ')].filter(Boolean).join(' · ')
  $('article h1').textContent = r.title
  $('#question').textContent = r.puzzle || r.story?.opening || 'Question pending.'
  $('#diagram').hidden = $('#record').hidden = r.id !== pilot
  $('details').open = false
  $('#answer').textContent = (r.id === pilot ? 'Original at 2 units — ' : '') + (r.solution || 'Solution pending verification.')
  $('#check').textContent = r.math_check || ''
  const source = r.source || {}
  $('#credit').textContent = source.credit || source.archive || ''
  if (/^https?:\/\//.test(source.url)) {
    const a = document.createElement('a')
    a.href = source.url
    a.target = '_blank'
    a.rel = 'noopener noreferrer'
    a.textContent = 'Open source ↗'
    $('#credit').append(' ',a)
  }
  $('#edit').hidden = r.status === 'published'
  $('#stage').value = r.status
  $('#notes').value = r.notes || ''
  $('#rating').value = r.rating || 0
  $('#saved').textContent = ''
}
async function load(key) {
  const data = await request('library')
  if (!data) return
  rows = data.sort((a,b)=>Number(b.id===pilot)-Number(a.id===pilot))
  $('#login').hidden = true
  $('#browse').hidden = $('main').hidden = $('#add').hidden = false
  $('#logout').hidden = location.port === '8770'
  show(rows.find(r=>r.id===key) || rows[0])
}
$('#search').oninput = $('#filter').onchange = list
$('#edit').oninput = () => {dirty = true; $('#saved').textContent = 'Unsaved'}
$('#edit').onsubmit = run(async () => {
  const key = await request('library',{id:current.id,status:$('#stage').value,notes:$('#notes').value,rating:Number($('#rating').value)})
  if (key) { await load(key); $('#saved').textContent = 'Saved' }
})
$('#add').onclick = () => { if (!dirty || confirm('Discard unsaved changes?')) $('dialog').showModal() }
$('#cancel').onclick = () => $('dialog').close()
$('#new').onsubmit = run(async () => {
  const key = await request('library',Object.fromEntries(new FormData($('#new'))))
  if (!key) return
  $('dialog').close()
  $('#new').reset()
  $('#search').value = $('#filter').value = ''
  await load(key)
  $('nav [aria-current=true]').scrollIntoView({block:'nearest'})
})
$('#login').onsubmit = run(async () => {
  await request('/api/login',{password:$('#password').value})
  $('#password').value = ''
  if (dirty) { $('#login').hidden = true; $('#browse').hidden = $('main').hidden = $('#add').hidden = $('#logout').hidden = false; $('#saved').textContent = 'Signed in. Save again.' } else await load()
})
$('#logout').onclick = run(async () => { await request('/api/logout',{}); location.reload() })
$('#look').onchange = () => $('#diagram').className = $('#look').value.toLowerCase()
$('#slide').oninput = () => {
  const k = Number($('#slide').value)
  const area = 18 + 2 * (k - 3) ** 2
  $("#area").textContent = "Preview at " + k + " units — " + area + " of 36. " + (k === 3 ? "Exactly half." : "More than half.")
  if (current?.id === pilot) $("#question").textContent = k === 2 ? current.puzzle : "The corner offset is now " + k + " units. Does blue cover more than half, exactly half, or less?"
  $('#offset').value = k
  $('#square').setAttribute('points',[k,0,6,k,6-k,6,0,6-k].join(' '))
}
$('#slide').oninput()
window.addEventListener('beforeunload',e=>{ if (dirty) {e.preventDefault(); e.returnValue = true} })
run(load)()
function toggleLibrary(open) {
  $('aside').classList.toggle('open',open)
  $('#browse').setAttribute('aria-expanded',String(open))
  if (open) $('#search').focus()
}
$('#browse').onclick = () => toggleLibrary(!$('aside').classList.contains('open'))
