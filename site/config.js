/* Where the live job list is loaded from. Jobs and courses are loaded from GitHub, which is updated automatically. */
window.T9_JOBS_URL = 'https://triple9careers.co.uk/feed.php?f=jobs.json';
window.T9_COURSES_URL = 'https://triple9careers.co.uk/feed.php?f=courses.json';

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

    /* Manual listings carry manualReviewUntil in two forms: ISO
       ("2027-01-08") and human ("8 Jan 2027"). Parse both (23 Dec 2026:
       ISO-only parsing hid 97 civilian jobs); anything else hides it. */
    const value = typeof job.manualReviewUntil === 'string' ? job.manualReviewUntil.trim() : '';
    const months = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
    let match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
    let year, month, day;
    if (match) {
      year = Number(match[1]); month = Number(match[2]); day = Number(match[3]);
    } else if ((match = /^(\d{1,2})[ -]([A-Za-z]+),?[ -](\d{4})$/.exec(value))) {
      month = months[match[2].slice(0, 3).toLowerCase()];
      if (month === undefined) return false;
      day = Number(match[1]); year = Number(match[3]);
    } else return false;
    const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
    const daysInMonth = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    if (year < 1 || month < 1 || month > 12 || day < 1 || day > daysInMonth[month - 1]) return false;

    const iso = String(year).padStart(4, '0') + '-' + String(month).padStart(2, '0') + '-' + String(day).padStart(2, '0');
    try {
      return iso >= ukDay(now === undefined ? new Date() : now);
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

/* JobPosting structured data lives on the individual /jobs/<slug>/ pages,
   which carry the full schema including datePosted and are listed in
   sitemap-jobs.xml. Listing pages must NOT inject JobPosting blocks: the
   feed has no true first-posted date, and injecting up to 50 postings
   without datePosted triggered a critical Google Search Console error
   (12 Dec 2026, missing "datePosted") that blocks those postings from
   Google for Jobs. Kept as a no-op so existing page calls stay harmless. */
window.T9_injectJobPosting = function () {};
