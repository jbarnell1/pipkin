export const esc = (text) =>
  String(text ?? '').replace(
    /[&<>"']/g,
    (c) =>
      ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
      })[c],
  )
export const icon = (id) =>
  `<svg class="icon" aria-hidden="true"><use href="/static/icons.svg#${id}"></use></svg>`
export const button = (act, label, cls = '', value = '', title = '', disabled = false) =>
  `<button type="button" class="${cls}" data-act="${act}" data-val="${esc(value)}"
    ${title ? `aria-label="${esc(title)}" title="${esc(title)}"` : ''} ${disabled ? 'disabled' : ''}>${label}</button>`
export const pip = button('pip', '<img src="/static/pip.webp" alt="">', 'mascot', '', 'Say hi to Pip')
export const choices = { pass: ['x', 'Pass'], maybe: ['star', 'Maybe'], love: ['heart', 'Love'] }
export const nav = {
  discover: ['layers', 'Discover'],
  list: ['bookmark', 'My list'],
  matches: ['heart', 'Matches'],
  rank: ['trophy', 'Rankings'],
}
export const styleOptions = [
  'Nature',
  'Vintage',
  'Literary',
  'Biblical',
  'Modern',
  'Short',
  'Timeless',
  'Rare',
]
const option = (value, label, active) =>
  `<option value="${esc(value)}" ${active ? 'selected' : ''}>${label}</option>`
export const field = (id, label, value, placeholder = '', limit = 500) => `
  <label>${label}<input name="${id}" value="${esc(value)}" maxlength="${limit}" placeholder="${placeholder}" autocomplete="off"></label>`
const pick = (id, label, items, current) =>
  `<label>${label}<select name="${id}">${items.map(([v, t]) => option(v, t, current === v)).join('')}</select></label>`
const stars =
  '<span class="twinkle">✦</span><span class="twinkle">✦</span><span class="twinkle">✦</span>'
const mood = (c) =>
  c.word?.[2] ||
  (c.tags.includes('Nature')
    ? 'leaf'
    : ['sun', 'origami', 'flower-2', 'rainbow', 'rocket', 'cloud', 'bird', 'star'][
        [...c.name].reduce((a, v) => a + v.codePointAt(0), 0) % 8
      ])
const emblem = (c) => `<div class="emblem ${mood(c)}">${stars}${icon(mood(c))}</div>`
const type = (c) =>
  `<span class="type ${c.gender}">${icon({ Girl: 'venus', Boy: 'mars', Unisex: 'orbit', Custom: 'pen-line' }[c.gender])}${c.gender}</span>`
const sound = (name) => button('speak', icon('volume-2'), 'circle sound', name, 'Hear ' + name)
const title = (c) =>
  `<h1 class="name" style="--letters:${Math.max(5, c.name.length)}">${esc(c.name)}</h1>`
const gloss = (c) =>
  c.word
    ? `“${c.word[0]}” <b>·</b> ${c.word[1]}`
    : c.peak
      ? `Peak year <b>·</b> ${c.peak}`
      : 'A name of your own'
const tags = (c) =>
  `<div class="tags">${c.tags
    .slice(0, 2)
    .map((t) => `<span>${t}</span>`)
    .join('')}${c.rank ? `<span>#${c.rank} in US</span>` : ''}</div>`

export function header(s, page) {
  return `<header><div class="brand">${pip}<button data-act="page" data-val="discover" class="wordmark">Pipkin</button></div>
  <nav aria-label="Main">${Object.entries(nav)
    .map(([id, [i, label]]) =>
      button(
        'page',
        icon(i) + label + (id === 'matches' && s.rank.length ? `<b>${s.rank.length}</b>` : ''),
        page === id ? 'active' : '',
        id,
      ),
    )
    .join('')}</nav>
  <div class="tools">${button('search', icon('search'), 'circle', '', 'Search or add a name')}
  ${button('account', `<span class="avatar">${esc(s.me[0])}</span><span class="user">${esc(s.me)}</span>${icon('chevron-down')}`, 'account', '', 'Your account and preferences')}</div></header>`
}

export function voteBar(selected) {
  return `<div class="votes">${Object.entries(choices)
    .map(([v, [i, t]]) =>
      button('vote', `<span>${icon(i)}</span>${t}`, v + (selected === v ? ' selected' : ''), v),
    )
    .join('')}</div>`
}

export function discover(s, c, filters) {
  const active = Object.values(filters).filter(Boolean).length
  return `<main class="discovery">
  <div class="deck">
    <div class="bar">${button('undo', icon('undo-2') + 'Undo', 'glass', '', s.undo ? 'Undo ' + s.undo : 'Nothing to undo', !s.undo)}
    ${button('shuffle', icon('shuffle'), 'circle glass', '', 'Shuffle names')}
    ${button('filters', icon('sliders-horizontal') + 'Filters' + (active ? ' · ' + active : ''), 'glass' + (active ? ' on' : ''))}</div>
    ${
      c
        ? `<div class="stack"><article id="card" class="paper" aria-live="polite">
      <div class="corners">${type(c)}${sound(c.name)}</div>
      ${emblem(c)}${title(c)}
      <div class="gloss">${gloss(c)}</div>
      ${tags(c)}
      <div class="cardfoot">${button('details', 'More about ' + esc(c.name) + icon('chevron-right'), 'text', c.name)}</div>
    </article></div>
    ${voteBar()}`
        : `<div class="paper empty">${pip}<h2>That’s the whole deck!</h2><p>Try different filters or add a name of your own.</p>${button('search', 'Find a name', 'primary')}</div>`
    }
    ${button('quiz', icon('sparkles') + (s.profile.styles ? 'Tune my deck' : 'Personalize my deck') + icon('chevron-right'), 'glass tune')}
  </div></main>`
}

export function row(c, note = '') {
  return button(
    'details',
    `${emblem(c)}<strong>${esc(c.name)}</strong><small>${esc(note)}</small>${icon('chevron-right')}`,
    'row',
    c.name,
  )
}

export function library(s, page, tab, rank, edit) {
  let content = ''
  if (page === 'list') {
    const names = s.history.filter((n) => s.votes[n] === tab)
    content = `<p>Your private vote history. Tap a name to change your mind.</p>
      <div class="tabs">${Object.entries({ love: 'Loved', maybe: 'Maybe', pass: 'Passed' })
        .map(([k, t]) =>
          button(
            'tab',
            t + ' · ' + s.history.filter((n) => s.votes[n] === k).length,
            tab === k ? 'on' : '',
            k,
          ),
        )
        .join('')}</div>
      ${names.map((n) => row(s.records[n], s.rank.includes(n) ? 'Matched' : '')).join('') || empty('No names here yet', 'Your votes will land here as you go.')}
      ${button('search', icon('plus') + 'Find or add a name', 'secondary wide')}`
  } else if (page === 'matches') {
    content = `<p>You and ${esc(s.partner)} both tapped Love.</p>
      ${
        s.rank.length
          ? s.rank.map((n) => row(s.records[n], '♥ ♥')).join('') +
            button('page', 'Rank our matches ' + icon('arrow-right'), 'primary wide', 'rank')
          : empty('Your first match awaits', 'Vote separately. A pair of hearts brings a name here.')
      }
      ${s.overlap.length ? `<h3>Worth another look</h3><p>Both of you chose Love or Maybe, with at least one Maybe.</p>${s.overlap.map((n) => row(s.records[n], 'You · ' + choices[s.votes[n]][1])).join('')}` : ''}`
  } else if (!s.rank.length) {
    content = empty('First, find a favorite', 'Once you both love a name, you can rank it here.')
  } else if (edit || !s.ranked) {
    content = `<p>Put your favorites first. You’ll see each other’s choices when you’ve both saved.</p>
      ${rank.length > 1 ? button('duel', icon('sparkles') + 'Help me choose in pairs', 'secondary pairs') : ''}
      ${rank.map((n, i) => `<div class="row"><b>${i + 1}</b><strong>${esc(n)}</strong>${button('up', icon('arrow-up'), 'circle', i, 'Raise ' + n, !i)}${button('down', icon('arrow-down'), 'circle', i, 'Lower ' + n, i === rank.length - 1)}</div>`).join('')}
      ${button('saveRank', 'Save my ranking', 'primary wide')}`
  } else {
    const score = (n) => s.rank.indexOf(n) + (s.theirs?.indexOf(n) || 0)
    const sorted = [...s.rank].sort((a, b) => score(a) - score(b) || a.localeCompare(b))
    content = s.theirs
      ? `<p>Your combined order, based on the sum of both positions. Equal scores share a place.</p>
      <div class="winner">${icon('trophy')}<h2>${sorted
        .filter((n) => score(n) === score(sorted[0]))
        .map(esc)
        .join(
          ' & ',
        )}</h2>${score(sorted[0]) === 0 ? 'Two first choices!' : 'Top of your list together'}</div>`
      : `<p>Saved! Waiting for ${esc(s.partner)} to rank the same set.</p>`
    content +=
      sorted
        .map((n) =>
          row(
            s.records[n],
            s.theirs
              ? `#${1 + sorted.findIndex((t) => score(t) === score(n))} · You ${s.rank.indexOf(n) + 1} / ${s.partner} ${s.theirs.indexOf(n) + 1}`
              : '#' + (s.rank.indexOf(n) + 1),
          ),
        )
        .join('') + button('editRank', 'Edit my ranking', 'secondary wide')
  }
  return `<main class="library paper"><div class="eyebrow">${icon(nav[page][0])} Pipkin</div><h1>${nav[page][1]}</h1>${content}</main>`
}
function empty(t, desc) {
  return `<section class="empty">${pip}<h2>${t}</h2><p>${desc}</p>${button('page', 'Discover names', 'primary', 'discover')}</section>`
}

export function details(c, s) {
  const full = [c.name, s.profile.middle, s.profile.surname].filter(Boolean).join(' ')
  const chart = c.history
    ?.map(
      (count, i) =>
        `<div title="${s.years[i]} · ${count}"><span style="height:${Math.round((count / Math.max(1, ...c.history)) * 80) + 2}px"></span>${String(s.years[i]).slice(2)}</div>`,
    )
    .join('')
  return `<div class="detail">${emblem(c)}${title(c)}<div class="gloss">${gloss(c)}</div>
    ${tags(c)}
    <div class="try"><small>Try it out loud</small><div><strong>${esc(full)}</strong>${sound(full)}</div>
      <p>${esc(
        full
          .split(' ')
          .map((w) => w[0].toUpperCase())
          .join(' · '),
      )} &nbsp; ${button('quiz', 'Edit family names', 'text')}</p>
      ${button('phrase', icon('dice-5') + 'Try a sentence', 'text', c.name)}<p id="phrase"></p>
    </div>
    ${
      chart
        ? `<details><summary>US popularity through 2025</summary>
      <div class="chart">${chart}</div>
      <p>Births across both groups in selected years, 1900 to 2025. Missing counts show as zero.</p>
      <p>${c.rank ? '#' + c.rank + ' for ' + c.group + ' in 2025.' : 'No published 2025 rank in the primary group.'} Peak single-group count in ${c.peak}. From SSA national data.</p></details>`
        : '<p>This spelling is outside our catalog. Vote to add it.</p>'
    }
    <small>${s.votes[c.name] ? 'Your vote · ' + choices[s.votes[c.name]][1] : 'Cast your vote'}</small>
    ${voteBar(s.votes[c.name])}</div>`
}

export function filtersForm(f) {
  return `<h2>Deck filters</h2><p>These apply to your deck on this device.</p>
    <form id="filters">
    ${pick(
      'gender',
      'Show me',
      [
        ['', 'All names'],
        ['Girl', 'Girls'],
        ['Boy', 'Boys'],
        ['Unisex', 'Unisex'],
      ],
      f.gender,
    )}
    ${pick(
      'size',
      'Length',
      [
        ['', 'Any length'],
        ['Short', 'Short · 1 to 4 letters'],
        ['Medium', 'Medium · 5 to 6'],
        ['Long', 'Long · 7 or more'],
      ],
      f.size,
    )}
    ${pick(
      'pop',
      'US popularity',
      [
        ['', 'Any popularity'],
        ['Top 100', 'Top 100'],
        ['Familiar', 'Familiar · 101 to 1,000'],
        ['Rare', 'Rare · outside the top 1,000'],
      ],
      f.pop,
    )}
    ${field('initial', 'Starting letters', f.initial, 'Any, or try A M S', 26)}
    <div class="buttons">${button('reset', 'Reset', 'secondary')}<button class="primary">Apply filters</button></div></form>`
}

export function quiz(p, step, s) {
  const pages = [
    `<h2>What feels like you?</h2><p>Pick any styles you like. Both of your answers shape the deck.</p>
     <div class="chips">${styleOptions.map((t) => button('style', t, p.styles.includes(t) ? 'on' : '', t)).join('')}</div>
     <h3>Which catch your ear?</h3><p>Choose a few as inspiration. You can vote on them later.</p>
     <div class="chips">${'Ivy Arthur Luna Rowan Theo Maeve Felix June Arlo Naomi Atlas Vera'
       .split(' ')
       .map((n) => button('sample', n, p.likes.split(/,\s*/).includes(n) ? 'on' : '', n))
       .join('')}</div>`,
    `<h2>Your family</h2><p>Separate names with commas. Leave any question blank. Names you like may appear for either of you.</p>
    ${field('likes', 'Names you’re drawn to', p.likes, 'Including the ones you’re on the fence about')}
    ${field('family', 'Parents, siblings and names already in use', p.family, 'These stay out of both decks')}
    ${field('honor', 'Who would you like to honor?', p.honor, 'We’ll echo their sounds without repeating names')}
    ${field('avoid', 'Any other names to skip?', p.avoid, 'Your shared no-go list')}`,
    `<h2>How does it sound?</h2><p>Try your picks with a middle and last name. These are saved for your own previews.</p>
    ${field('middle', 'Middle name', p.middle, 'Optional', 35)}${field('surname', 'Family name', p.surname, 'Optional', 35)}
    <p>${esc(s.partner)} ${s.partnerReady ? 'has answered too.' : 'can answer separately at any time.'} You can change your answers whenever you like.</p>`,
  ]
  return `<div class="eyebrow">${icon('sparkles')} My questionnaire · ${step + 1} of 3</div><form id="quiz">${pages[step]}
    <div class="buttons">${step ? button('back', 'Back', 'secondary') : ''}<button class="primary">${step === 2 ? 'Make my deck' : 'Next ' + icon('arrow-right')}</button></div></form>`
}
