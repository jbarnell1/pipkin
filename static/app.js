import {
  esc,
  icon,
  button,
  pip,
  header,
  discover,
  library,
  details,
  filtersForm,
  quiz,
  row,
  field,
  nav,
} from './views.js'

const $ = (selector) => document.querySelector(selector)
const sheet = $('#sheet')
const demo = document.body.dataset.demo === '1'
let s,
  filters = {},
  page = 'discover',
  tab = 'love',
  editing = false,
  rank = [],
  draft,
  step,
  seed = crypto.getRandomValues(new Uint32Array(1))[0]
let current,
  focusCard,
  timer,
  busy = false,
  searchResults = [],
  count = 0,
  drag,
  confetti
let duel
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const reduce = matchMedia('(prefers-reduced-motion: reduce)')
try {
  document.body.classList.toggle('evening', localStorage.getItem('pipkin.sky') === 'evening')
} catch {}
function toast(text) {
  clearTimeout(timer)
  const el = $('#toast')
  if (sheet.open) sheet.append(el)
  else document.body.append(el)
  $('#toast').textContent = text
  $('#toast').classList.add('visible')
  timer = setTimeout(() => $('#toast').classList.remove('visible'), 2900)
}
async function post(url, data = {}) {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (response.status === 401) {
    location.reload()
    throw Error('Please sign in again.')
  }
  if (!response.ok)
    throw Error(
      {
        400: 'Check your names. Use letters, hyphens, apostrophes and commas between names.',
        409: 'Your matches changed. Refresh to rank the new list.',
      }[response.status] || 'Couldn’t save that. Please try again.',
    )
  return response.json()
}
function modal(html) {
  document.body.append($('#toast'))
  sheet.innerHTML = button('close', icon('x'), 'close circle', '', 'Close') + html
  if (!sheet.open) sheet.showModal()
  sheet.scrollTop = 0
}
sheet.addEventListener('close', () => {
  document.body.append($('#toast'))
  focusCard = null
  searchResults = []
})
sheet.addEventListener('click', (e) => {
  if (e.target === sheet) {
    const b = sheet.getBoundingClientRect()
    if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom)
      sheet.close()
  }
})
function render() {
  $('#root').innerHTML =
    header(s, page) +
    (page === 'discover' ? discover(s, current, filters) : library(s, page, tab, rank, editing))
  document.title = nav[page][1] + ' · Pipkin'
}
function go(dest) {
  page = dest
  editing = false
  rank = [...s.rank]
  sheet.close()
  render()
  window.scrollTo(0, 0)
}
function burst() {
  if (reduce.matches) return
  confetti?.remove()
  confetti = document.createElement('div')
  confetti.className = 'burst'
  ;(sheet.open ? sheet : document.body).append(confetti)
  for (let i = 0; i < 32; i++) {
    const piece = document.createElement('i')
    confetti.append(piece)
    piece.textContent = ['✦', '♥', '●', '✿'][i % 4]
    piece.style.color = ['#ffac35', '#f6757b', '#a283d1', '#76af97'][i % 4]
    const angle = (i * 2 * Math.PI) / 32,
      d = 60 + Math.random() * 230
    piece.animate(
      [
        { transform: 'scale(.3)' },
        { opacity: 1, offset: 0.5 },
        {
          transform: `translate(${Math.sin(angle) * d}px,${Math.cos(angle) * d}px) rotate(120deg)`,
          opacity: 0,
        },
      ],
      { duration: 800 + Math.random() * 450, fill: 'forwards', easing: 'ease-out' },
    )
  }
  const node = confetti
  setTimeout(() => node.remove(), 1400)
}
function celebrate(name) {
  modal(`<div class="empty">${pip}<div class="eyebrow">It’s a match!</div><h1>${esc(name)}</h1>
    <p>You and ${esc(s.partner)} both fell for this one.</p>${button('page', 'See our matches', 'primary wide', 'matches')}${button('close', 'Keep going', 'text wide')}</div>`)
  burst()
}
// Insert each next name into a sorted list using one pairwise choice per step.
function pair(choice) {
  if (!choice) duel = { sorted: rank.slice(0, 1), lo: 0, hi: 1, round: 0 }
  const d = duel
  if (choice === 'new') d.hi = d.mid
  if (choice === 'old') d.lo = d.mid + 1
  if (d.lo === d.hi) {
    d.sorted.splice(d.lo, 0, rank[d.sorted.length])
    d.lo = 0
    d.hi = d.sorted.length
    if (d.sorted.length === rank.length) {
      rank = d.sorted
      sheet.close()
      render()
      burst()
      toast('Review the order, then save your ranking.')
      return
    }
  }
  d.mid = Math.floor((d.lo + d.hi) / 2)
  const candidate = (name, side) => button('pair', esc(name), 'candidate', side)
  modal(`<div class="eyebrow">Round ${++d.round}</div><h2>Which feels right?</h2>
    <p>Picture calling their name across the playground.</p>
    ${candidate(rank[d.sorted.length], 'new')}<p class="or">or</p>${candidate(d.sorted[d.mid], 'old')}
    <p>${d.sorted.length} of ${rank.length} names placed · Your choices are private until you save.</p>`)
}
const localKey = () => 'pipkin.filters.' + s.me
async function sync(update = {}, restore) {
  const prev = s
  const next = await post('/api/state', { filters, seed, ...update })
  s = next
  if (!prev) {
    try {
      filters = JSON.parse(localStorage.getItem(localKey())) || {}
    } catch {}
    if (Object.keys(filters).length) return sync()
  }
  const added = prev && s.rank.find((n) => !prev.rank.includes(n))
  rank = [...s.rank]
  if (update.action === 'rank') editing = false
  current = restore || s.deck[0]
  sheet.close()
  render()
  if (added) celebrate(added)
}
async function vote(v) {
  if (busy) return
  const c = focusCard || current
  if (!c) return
  busy = true
  const card = sheet.open ? null : $('#card')
  const dx = v === 'pass' ? -470 : v === 'love' ? 470 : 0
  const fly =
    card &&
    !reduce.matches &&
    card.animate(
      [
        { transform: card.style.transform || 'none' },
        { transform: `translate(${dx}px,${dx ? 35 : -260}px) rotate(${dx / 20}deg)`, opacity: 0 },
      ],
      { duration: 235, fill: 'forwards', easing: 'ease-in' },
    )
  try {
    if (fly) await wait(220)
    const restore = current && current.name !== c.name ? current : null
    await sync({ action: 'vote', vote: v, name: c.name }, restore)
    if (!sheet.open && v === 'love') burst()
    if (!sheet.open && s.history.length % 10 === 0)
      toast(s.history.length + ' names explored together with Pip!')
  } catch (e) {
    fly?.cancel()
    toast(e.message)
  } finally {
    busy = false
  }
}
function readAloud(text) {
  if (!window.speechSynthesis) return toast('Speech isn’t available in this browser.')
  const voice = speechSynthesis.getVoices().find((v) => v.localService && v.lang.startsWith('en'))
  if (!voice) return toast('No local English voice found on this device.')
  speechSynthesis.cancel()
  const line = new SpeechSynthesisUtterance(text)
  line.voice = voice
  line.rate = 0.88
  line.onerror = () => toast('Couldn’t play this voice.')
  speechSynthesis.speak(line)
}
window.speechSynthesis?.getVoices()
function account() {
  modal(`<div class="eyebrow">Your account</div><h2>${esc(s.me)} &amp; ${esc(s.partner)}</h2>
  <p>Signed in as ${esc(s.me)}${demo ? ' in the local demo' : ' with Pocket ID'}. Your votes stay separate until there’s a match or a shared maybe.</p>
  ${button('quiz', icon('sparkles') + 'My questionnaire', 'primary wide')}
  ${button('sky', document.body.classList.contains('evening') ? icon('sun') + 'Bring back the sunshine' : icon('moon') + 'Show me the stars', 'secondary wide')}
  <p>${s.history.length} votes · ${s.rank.length} matches · ${s.total.toLocaleString()} names</p>
  <details><summary>How Pipkin works</summary><p>Swipe left to pass, right to love or up for maybe. Arrow keys work too. Your styles, names and votes influence what comes up for both of you. Filters apply only to you. Searches can bypass skips.</p>
  <p>US name categories use reported births. Unisex means at least 20% in each group over 2016–25, or all years for older names. Rankings use the more frequent group. Word notes are examples. Device voices may pronounce names differently.</p></details>
  ${demo ? button('demo', 'Switch demo profile', 'secondary wide', s.me === 'Alex' ? 'sam' : 'alex') : ''}
  ${button('logout', icon('log-out') + 'Sign out of Pipkin', 'secondary wide')}
  <a class="source" href="https://github.com/jbarnell1/pipkin">Source &amp; licenses · AGPL v3</a>`)
}
function questionnaire() {
  modal(quiz(draft, step, s))
}
function getDraft() {
  Object.assign(draft, Object.fromEntries(new FormData($('#quiz'))))
}
function findCard(name) {
  return (
    searchResults.find((c) => c.name === name) ||
    s.records[name] ||
    s.deck.find((c) => c.name === name) ||
    current
  )
}
function showSearch() {
  modal(
    `<h2>Find a name</h2><p>Search your catalog or try your own spelling.</p>${field('query', 'Name', '', 'Start typing…', 35)}<div id="results"></div>`,
  )
  $('input[name=query]').focus()
}
let queryTimer
document.addEventListener('input', (e) => {
  if (e.target.name !== 'query') return
  const input = e.target,
    q = input.value.trim()
  clearTimeout(queryTimer)
  if (!q) {
    $('#results').innerHTML = ''
    return
  }
  queryTimer = setTimeout(async () => {
    try {
      const results = await post('/api/search', { q })
      if (input.isConnected && q === input.value.trim()) {
        searchResults = results
        $('#results').innerHTML = results
          .map((c) => row(c, c.gender === 'Custom' ? 'Add spelling' : c.gender))
          .join('')
      }
    } catch (e) {
      toast(e.message)
    }
  }, 160)
})
async function act(a, v, el) {
  if (busy) return
  switch (a) {
    case 'demo':
      await post('/demo/' + v)
      location.reload()
      break
    case 'logout':
      await post('/logout')
      location.reload()
      break
    case 'sky': {
      const night = document.body.classList.toggle('evening')
      try {
        localStorage.setItem('pipkin.sky', night ? 'evening' : 'day')
      } catch {}
      if (sheet.open) account()
      break
    }
    case 'bunnies': {
      if (reduce.matches) {
        toast('Some bunny loves you.')
        break
      }
      for (let i = 0; i < 7; i++) {
        const heart = document.createElement('i')
        heart.textContent = '♥'
        el.append(heart)
        heart.animate(
          [
            { opacity: 0 },
            { opacity: 1, offset: 0.25 },
            { opacity: 0, transform: `translate(${Math.random() * 120 - 60}px,-100px) scale(1.4)` },
          ],
          { duration: 1200, delay: i * 140, fill: 'both' },
        ).onfinish = () => heart.remove()
      }
      break
    }
    case 'close':
      sheet.close()
      break
    case 'pip':
      count++
      el.animate(
        [
          { transform: 'rotate(0)' },
          { transform: 'rotate(-18deg) scale(1.2)' },
          { transform: 'rotate(12deg)' },
          { transform: 'none' },
        ],
        { duration: reduce.matches ? 0 : 440 },
      )
      if (count % 3 === 0) burst()
      toast(
        [
          'Pip says hi!',
          'A tiny peach with a very big job.',
          'You found the confetti button!',
          'There are two bunnies in the meadow.',
        ][(count - 1) % 4],
      )
      break
    case 'duel':
      pair()
      break
    case 'pair':
      pair(v)
      break
    case 'page':
      go(v)
      break
    case 'account':
      account()
      break
    case 'tab':
      tab = v
      render()
      break
    case 'vote':
      await vote(v)
      break
    case 'undo': {
      const c = s.records[s.undo]
      await sync({ action: 'undo' }, c)
      toast('Undid your vote for ' + c.name)
      break
    }
    case 'shuffle':
      seed = crypto.getRandomValues(new Uint32Array(1))[0]
      await sync()
      break
    case 'speak':
      readAloud(v)
      break
    case 'phrase': {
      const phrases = [
        `Good morning, ${v}! Did you sleep well?`,
        `${v}, let’s go on an adventure!`,
        `I’m so proud of you, ${v}.`,
        `Hi, I’m ${v}. It’s lovely to meet you.`,
        `Please welcome our next speaker, ${v}!`,
      ]
      const target = $('#phrase')
      target.textContent = phrases[(phrases.indexOf(target.textContent) + 1) % phrases.length]
      break
    }
    case 'search':
      showSearch()
      break
    case 'details':
      focusCard = findCard(v)
      modal(details(focusCard, s))
      break
    case 'filters':
      modal(filtersForm(filters))
      break
    case 'reset':
      modal(filtersForm({}))
      break
    case 'quiz':
      draft = { styles: [], likes: '', ...structuredClone(s.profile) }
      step = 0
      questionnaire()
      break
    case 'style':
    case 'sample': {
      const list = a === 'style' ? draft.styles : draft.likes.split(/,\s*/).filter(Boolean)
      if (list.includes(v)) list.splice(list.indexOf(v), 1)
      else list.push(v)
      if (a === 'sample') draft.likes = list.join(', ')
      el.classList.toggle('on', list.includes(v))
      break
    }
    case 'back':
      getDraft()
      step--
      questionnaire()
      break
    case 'editRank':
      editing = true
      render()
      break
    case 'up':
    case 'down': {
      const j = +v + (a === 'up' ? -1 : 1)
      ;[rank[v], rank[j]] = [rank[j], rank[v]]
      render()
      break
    }
    case 'saveRank':
      await sync({ action: 'rank', rank })
      if (s.theirs) burst()
      break
  }
}
document.addEventListener('click', (e) => {
  const el = e.target.closest('[data-act]')
  if (el && !el.disabled) act(el.dataset.act, el.dataset.val, el).catch((e) => toast(e.message))
})
document.addEventListener('submit', async (e) => {
  e.preventDefault()
  if (busy) return
  try {
    if (e.target.id === 'quiz') {
      getDraft()
      if (step < 2) {
        step++
        questionnaire()
        return
      }
      busy = true
      await sync({ action: 'profile', profile: draft })
      go('discover')
      toast('Your deck is ready!')
    } else if (e.target.id === 'filters') {
      filters = Object.fromEntries(new FormData(e.target))
      await sync()
      try {
        localStorage.setItem(localKey(), JSON.stringify(filters))
      } catch {}
    }
  } catch (e) {
    toast(e.message)
  } finally {
    busy = false
  }
})
document.addEventListener('keydown', (e) => {
  if (!s || page !== 'discover' || sheet.open || busy || e.repeat || e.altKey || e.ctrlKey || e.metaKey)
    return
  const v = { ArrowLeft: 'pass', ArrowRight: 'love', ArrowUp: 'maybe' }[e.key]
  if (v) {
    e.preventDefault()
    vote(v)
  }
})
document.addEventListener('pointerdown', (e) => {
  const el = e.target.closest('#card')
  if (!el || e.target.closest('button') || busy || !e.isPrimary) return
  drag = { el, x: e.clientX, y: e.clientY, id: e.pointerId }
  el.setPointerCapture(e.pointerId)
})
document.addEventListener('pointermove', (e) => {
  if (!drag || drag.id !== e.pointerId) return
  const dx = e.clientX - drag.x,
    dy = e.clientY - drag.y
  drag.el.style.transform = `translate(${dx}px,${dy}px) rotate(${dx / 16}deg)`
  drag.el.dataset.hint =
    dy < -60 && -dy > Math.abs(dx) ? 'Maybe' : dx > 60 ? 'Love' : dx < -60 ? 'Pass' : ''
})
for (const event of ['pointerup', 'pointercancel'])
  document.addEventListener(event, (e) => {
    if (!drag || drag.id !== e.pointerId) return
    const hint = drag.el.dataset.hint
    if (hint && event === 'pointerup') vote(hint.toLowerCase())
    else {
      drag.el.style.transform = ''
      drag.el.dataset.hint = ''
    }
    drag = null
  })
if (document.body.dataset.signed === '1') {
  sync().catch((e) => {
    $('#root').innerHTML = '<main class="center"><a class="primary" href="/">Try again</a></main>'
    toast(e.message)
  })
  setInterval(async () => {
    if (!s || busy || editing || sheet.open || document.hidden || drag || (page === 'rank' && !s.ranked))
      return
    const before = s
    try {
      const next = await post('/api/state', { filters, seed })
      if (before !== s || busy || editing || sheet.open || drag) return
      const added = next.rank.find((n) => !s.rank.includes(n))
      if (
        JSON.stringify([s.rank, s.theirs, s.overlap, s.history, s.partner]) !==
        JSON.stringify([next.rank, next.theirs, next.overlap, next.history, next.partner])
      ) {
        s = next
        rank = [...s.rank]
        if (s.votes[current?.name]) current = s.deck[0]
        render()
        if (added) celebrate(added)
      }
    } catch {}
  }, 15000)
}
