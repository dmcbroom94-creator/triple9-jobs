/* Where the live job list is loaded from. Jobs and courses are loaded from GitHub, which is updated automatically. */
window.T9_JOBS_URL = 'https://raw.githubusercontent.com/dmcbroom94-creator/triple9-jobs/main/jobs.json';
window.T9_COURSES_URL = 'https://raw.githubusercontent.com/dmcbroom94-creator/triple9-jobs/main/courses.json';

(function () {
  /* Format by named parts, not locale-dependent date ordering. */
  function ukDay(now) {
    const parts = new Intl.DateTimeFormat('en-GB-u-ca-gregory-nu-latn', {
      timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit'
    }).formatToParts(now);
    const get = (type) => parts.find((part) => part.type === type).value;
    const year = get('year').padStart(4, '0');
    const month = get('month').padStart(2, '0');
    const day = get('day').padStart(2, '0');
    if (!/^\d{4}$/.test(year) || !/^\d{2}$/.test(month) || !/^\d{2}$/.test(day)) throw new Error('Invalid UK date');
    return year + '-' + month + '-' + day;
  }

  /* Manual listings are visible through their UK review date. The optional
     Date argument is useful for testing; ordinary listings need no date. */
  window.T9_isJobWithinReview = function (job, now) {
    if (!job || typeof job !== 'object') return false;
    if (!Object.prototype.hasOwnProperty.call(job, 'manualReviewUntil')) return true;

    const value = job.manualReviewUntil;
    const match = typeof value === 'string' && /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
    if (!match) return false;
    const year = Number(match[1]), month = Number(match[2]), day = Number(match[3]);
    const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
    const daysInMonth = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    if (year < 1 || month < 1 || month > 12 || day < 1 || day > daysInMonth[month - 1]) return false;

    try {
      return value >= ukDay(now === undefined ? new Date() : now);
    } catch (e) {
      /* If the current UK date cannot be determined, hide manual listings. */
      return false;
    }
  };

  /* A page left open overnight must also update, including across BST changes. */
  window.T9_scheduleReviewRefresh = function (refresh) {
    if (typeof refresh !== 'function' || typeof window.setTimeout !== 'function') return;
    function schedule() {
      try {
        const now = Date.now(), today = ukDay(new Date(now));
        let low = now, high = now + 26 * 60 * 60 * 1000;
        while (high - low > 1000) {
          const mid = Math.floor((low + high) / 2);
          if (ukDay(new Date(mid)) === today) low = mid;
          else high = mid;
        }
        window.setTimeout(function () { refresh(); schedule(); }, high - now + 1);
      } catch (e) {
        /* The review helper already hides manual jobs when UK dates fail. */
      }
    }
    schedule();
    if (typeof document !== 'undefined' && document.addEventListener) {
      document.addEventListener('visibilitychange', function () {
        if (document.visibilityState === 'visible') refresh();
      });
    }
  };
})();

/* JobPosting structured data for Google for Jobs. Called with a page's
   filtered job list after the live feed loads; builds one JSON-LD block
   (max 50 jobs) from the feed's own fields. No datePosted is set: the feed
   carries no true first-posted date, and guessing one would be misleading.
   Best-effort only: any failure must never break the page. */
window.T9_injectJobPosting = function (jobs) {
  try {
    if (!Array.isArray(jobs) || !jobs.length) return;
    var MONTHS = { january: 0, february: 1, march: 2, april: 3, may: 4, june: 5, july: 6, august: 7, september: 8, october: 9, november: 10, december: 11, jan: 0, feb: 1, mar: 2, apr: 3, jun: 5, jul: 6, aug: 7, sep: 8, sept: 8, oct: 9, nov: 10, dec: 11 };
    function parseClose(s) {
      if (typeof s !== 'string') return null;
      var m = /(\d{1,2})\s+([A-Za-z]+)\s*,?\s*(\d{4})/.exec(s);
      if (!m) return null;
      var mo = MONTHS[m[2].toLowerCase()];
      if (mo == null) return null;
      var d = new Date(Date.UTC(+m[3], mo, +m[1]));
      return isNaN(d.getTime()) ? null : d.toISOString().slice(0, 10);
    }
    function salary(job) {
      var min = (typeof job.pmin === 'number') ? job.pmin : null;
      var max = (typeof job.pmax === 'number') ? job.pmax : null;
      if (min == null && typeof job.pay === 'string') {
        var m = /\u00a3([\d,]+)\s*[\u2013-]\s*\u00a3([\d,]+)/.exec(job.pay);
        if (!m) m = /\u00a3([\d,]+)[^\u00a3]{0,60}?to \u00a3([\d,]+)/.exec(job.pay);
        if (m) { min = +m[1].replace(/,/g, ''); max = +m[2].replace(/,/g, ''); }
      }
      if (min == null) return undefined;
      var s = { '@type': 'MonetaryAmount', currency: 'GBP', value: { '@type': 'QuantitativeValue', unitText: 'YEAR' } };
      s.value.minValue = min;
      if (max != null) s.value.maxValue = max;
      return s;
    }
    var list = jobs.slice(0, 50).map(function (job) {
      var place = String(job.place || '').replace(/,\s*United Kingdom\s*$/i, '').trim();
      var jp = {
        '@type': 'JobPosting',
        title: job.title,
        description: job.title + ' at ' + (job.org || '') + (place ? ' (' + place + ')' : '') + (job.pay ? '. Pay: ' + job.pay : '') + ' See the full advert on Triple 9 Careers for eligibility, closing date and how to apply.',
        hiringOrganization: { '@type': 'Organization', name: job.org || 'Triple 9 Careers' },
        jobLocation: { '@type': 'Place', address: { '@type': 'PostalAddress', addressLocality: place || undefined, addressCountry: 'GB' } },
        url: job.url
      };
      var sal = salary(job);
      if (sal) jp.baseSalary = sal;
      var vt = parseClose(job.closes);
      if (vt) jp.validThrough = vt;
      return jp;
    });
    var old = document.getElementById('t9-jobposting-ld');
    if (old) old.remove();
    var el = document.createElement('script');
    el.type = 'application/ld+json';
    el.id = 't9-jobposting-ld';
    el.textContent = JSON.stringify({ '@context': 'https://schema.org', '@graph': list });
    document.head.appendChild(el);
  } catch (e) { /* never break the page */ }
};
