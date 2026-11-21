/* Local static search for the editorial search page.
 *
 * Progressive enhancement: the page is browsable without JavaScript via its
 * noscript links, and every state (loading, prompt, no results, unavailable
 * index, empty index) is announced explicitly in #search-status.
 *
 * Safety: all query and index text is rendered through textContent only;
 * no HTML strings are ever assembled or injected into the document.
 */
(function (global) {
  'use strict';

  var INDEX_URL = '/search-index.json';
  var MAX_RESULTS = 40;

  function normalize(value) {
    return String(value == null ? '' : value).toLowerCase();
  }

  function tokenize(query) {
    return normalize(query).split(/\s+/).filter(Boolean);
  }

  function countHits(haystack, term) {
    var hits = 0;
    var at = 0;
    while ((at = haystack.indexOf(term, at)) !== -1) {
      hits += 1;
      at += term.length;
    }
    return hits;
  }

  /* Plain substring scoring; the query is never compiled into a RegExp, so
     arbitrary input (regex syntax, angle brackets, Unicode) is inert. */
  function score(record, terms) {
    var title = normalize(record.title);
    var text = normalize(record.text || '');
    var hits = 0;
    var titleHits = 0;
    for (var i = 0; i < terms.length; i += 1) {
      hits += countHits(text, terms[i]);
      titleHits += countHits(title, terms[i]);
    }
    if (!hits && !titleHits) return null;
    return { record: record, terms: terms, hits: hits, titleHits: titleHits };
  }

  function search(records, query) {
    var terms = tokenize(query);
    var out = [];
    if (!terms.length) return out;
    (records || []).forEach(function (record) {
      var s = score(record, terms);
      if (s) out.push(s);
    });
    out.sort(function (a, b) {
      return b.titleHits - a.titleHits || b.hits - a.hits
        || String(a.record.title).localeCompare(String(b.record.title));
    });
    return out.slice(0, MAX_RESULTS);
  }

  /* Snippet windowed around the first term match, for display next to a result. */
  function snippet(record, terms, radius) {
    var paras = record.paragraphs && record.paragraphs.length
      ? record.paragraphs
      : [record.text || ''];
    var hay = String(record.text || '');
    for (var i = 0; i < paras.length; i += 1) {
      var low = normalize(paras[i]);
      var found = false;
      for (var j = 0; j < terms.length; j += 1) {
        if (low.indexOf(terms[j]) !== -1) { found = true; break; }
      }
      if (found) { hay = String(paras[i]); break; }
    }
    return windowText(hay, terms, radius == null ? 240 : radius);
  }

  function windowText(text, terms, radius) {
    var low = normalize(text);
    var at = -1;
    for (var i = 0; i < terms.length; i += 1) {
      var hit = low.indexOf(terms[i]);
      if (hit !== -1 && (at === -1 || hit < at)) at = hit;
    }
    if (at === -1) {
      return text.length > radius ? text.slice(0, radius) + '\u2026' : text;
    }
    var start = Math.max(0, at - Math.floor(radius / 2));
    var end = Math.min(text.length, start + radius);
    if (end - start < radius) start = Math.max(0, end - radius);
    return (start > 0 ? '\u2026' : '') + text.slice(start, end).trim()
      + (end < text.length ? '\u2026' : '');
  }

  /* DOM helpers: every piece of text enters the document via textContent. */

  function renderResults(doc, list, hits) {
    while (list.firstChild) list.removeChild(list.firstChild);
    (hits || []).forEach(function (hit) {
      var li = doc.createElement('li');
      var link = doc.createElement('a');
      link.setAttribute('href', hit.record.url);
      link.setAttribute('class', 'result-title');
      link.textContent = hit.record.title;
      li.appendChild(link);
      var urlLine = doc.createElement('span');
      urlLine.setAttribute('class', 'result-url');
      urlLine.textContent = hit.record.url;
      li.appendChild(urlLine);
      var para = doc.createElement('p');
      para.textContent = snippet(hit.record, hit.terms);
      li.appendChild(para);
      list.appendChild(li);
    });
  }

  var STATUS_TEXT = {
    loading: 'Loading the search index\u2026',
    prompt: 'Type a word or phrase to search published investigations, evidence and methodology.',
    unavailable: 'The search index is not available right now. Browse the investigations index or the archive instead.',
    empty: 'The search index is empty right now. Browse the investigations index or the archive instead.',
    noResults: 'No published pages match \u201c{query}\u201d. Try different words, or browse the investigations index and the archive instead.',
    count: '{count} published {pages} match \u201c{query}\u201d.'
  };

  function init(doc, options) {
    var opts = options || {};
    var form = doc.getElementById('search-form');
    var input = doc.getElementById('q');
    var statusEl = doc.getElementById('search-status');
    var list = doc.getElementById('search-results');
    if (!form || !input || !statusEl || !list) return;

    var fetchImpl = opts.fetchImpl || (typeof fetch === 'function' ? fetch : null);
    var location = opts.location
      || (typeof window !== 'undefined' && window.location ? window.location : { search: '' });
    var history = opts.history
      || (typeof window !== 'undefined' && window.history ? window.history : null);

    var records = null;

    function setStatus(text) { statusEl.textContent = text; }

    function queryFromLocation() {
      try {
        return new URLSearchParams(location.search || '').get('q') || '';
      } catch (err) {
        return '';
      }
    }

    function runSearch(query) {
      if (records === null) return; // index still loading or unavailable
      var q = String(query || '').trim();
      if (!q) {
        renderResults(doc, list, []);
        setStatus(STATUS_TEXT.prompt);
        return;
      }
      var hits = search(records, q);
      renderResults(doc, list, hits);
      if (!hits.length) {
        setStatus(STATUS_TEXT.noResults.replace('{query}', q));
      } else {
        setStatus(STATUS_TEXT.count
          .replace('{count}', String(hits.length))
          .replace('{pages}', hits.length === 1 ? 'page' : 'pages')
          .replace('{query}', q));
      }
    }

    function loadIndex() {
      setStatus(STATUS_TEXT.loading);
      if (!fetchImpl) {
        records = [];
        renderResults(doc, list, []);
        setStatus(STATUS_TEXT.unavailable);
        return;
      }
      Promise.resolve(fetchImpl(INDEX_URL)).then(function (res) {
        if (!res || res.ok === false) throw new Error('search index fetch failed');
        return res.json();
      }).then(function (data) {
        if (!Array.isArray(data) || !data.length) {
          records = [];
          renderResults(doc, list, []);
          setStatus(STATUS_TEXT.empty);
          return;
        }
        records = data;
        var q = String(input.value || '').trim() || queryFromLocation();
        if (q) input.value = q;
        runSearch(q);
      }).catch(function () {
        records = [];
        renderResults(doc, list, []);
        setStatus(STATUS_TEXT.unavailable);
      });
    }

    form.addEventListener('submit', function (event) {
      if (event && typeof event.preventDefault === 'function') event.preventDefault();
      var q = String(input.value || '');
      if (history && typeof history.replaceState === 'function') {
        try {
          var params = new URLSearchParams(location.search || '');
          if (q.trim()) params.set('q', q); else params.delete('q');
          var next = params.toString()
            ? '?' + params.toString()
            : (location.pathname || '/search/');
          history.replaceState(null, '', next);
        } catch (err) { /* URL state is cosmetic; search still runs */ }
      }
      runSearch(q);
    });

    loadIndex();
  }

  var lib = {
    INDEX_URL: INDEX_URL,
    normalize: normalize,
    tokenize: tokenize,
    countHits: countHits,
    score: score,
    search: search,
    snippet: snippet,
    windowText: windowText,
    renderResults: renderResults,
    init: init
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = lib; // Node test harness
  } else {
    global.InsightGapsSearch = lib;
  }

  if (typeof document !== 'undefined' && document.getElementById) {
    var boot = function () { lib.init(document); };
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', boot);
    } else {
      boot();
    }
  }
})(typeof window !== 'undefined' ? window : globalThis);
