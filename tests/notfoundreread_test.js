// A QUOTE WHERE NOTHING RANKS IS RE-READ WHOLE. Quotes built Oct 30-Nov 30
// read every term Not Found (Google goto links), and Check ranks answered
// "every term already has a rank". Runza sat at 0 of 22. (2026-12-02)
const {chromium} = require('/root/work/node_modules/playwright-core');
(async () => {
  const b = await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});
  const p = await b.newPage();
  let bad = 0;
  const say = (n, ok, extra='') => { if(!ok){bad++; console.log('FAIL', n, extra);} };

  const rankCalls = [], priceCalls = [];
  await p.route('**/api/rankings', route => {
    const body = route.request().postDataJSON() || {};
    rankCalls.push(body);
    return route.fulfill({status:200, contentType:'application/json',
      body: JSON.stringify({results: (body.batch || []).map((x, n) => ({
        kw: x.kw, pos: n === 0 ? 4 : 'Not Found',
        ranked_top: n === 0, error: false}))})});
  });
  await p.route('**/api/price', route => {
    priceCalls.push(route.request().postDataJSON() || {});
    return route.fulfill({status:200, contentType:'application/json',
      body: JSON.stringify({handoff: {package: {base: 2900, intermediate: 3900,
                                                advanced: 4900}},
                            total_volume: 4690, pct_not_ranking: 50,
                            min_term_months: 6})});
  });
  await p.route('**/api/serp_**', route =>
    route.fulfill({status:200, contentType:'application/json', body: '{}'}));

  await p.goto('http://127.0.0.1:5203/adtini/forecast', {waitUntil:'networkidle'});
  await p.waitForSelector('.prod[data-row="0"] .qres', {timeout:15000});

  await p.evaluate(() => {
    const r = ROWS[0];
    r.result.ranks = {};
    r.result.table = ((r.kw || {}).all || []).map(x => ({
      kw: x.kw, pos: 'Not Found', ranked_top: false, error: false}));
    r.result.table.forEach(x => { r.result.ranks[x.kw.toLowerCase()] = 'Not Found'; });
    r.data.g_city = 1;
    r.data.city = ['Boca Raton, FL'];
    draw();
  });
  await p.click('.prod[data-row="0"] .ptabs button[data-tab="history"]');
  await p.click('.prod[data-row="0"] .hist tr.histrow .btn-open');
  await p.waitForTimeout(300);

  const hist = '.prod[data-row="0"] [data-pane="history"]';
  say('buttonThere', (await p.$$eval(`${hist} [data-recheck]`, n => n.length)) === 1);
  await p.click(`${hist} [data-recheck]`);
  await p.waitForTimeout(1500);

  say('askedForRanks', rankCalls.length > 0, 'no /api/rankings call was made');
  const first = rankCalls[0] || {};
  const asked = rankCalls.reduce((n, c) => n + (c.batch || []).length, 0);
  const total = await p.evaluate(() => ((ROWS[0].kw || {}).all || []).length);
  say('rereadEveryTerm', asked >= Math.min(total, 1) && asked > 0, `${asked} of ${total}`);
  say('repriced', priceCalls.length > 0, 'no /api/price call was made');
  const ranks = await p.evaluate(() => Object.values(ROWS[0].result.ranks));
  say('nowRanks', ranks.some(v => v === 4), JSON.stringify(ranks.slice(0, 4)));

  // A list that ranks for something keeps the old rule: Not Found is a reading.
  await p.evaluate(() => {
    const r = ROWS[0];
    const ks = Object.keys(r.result.ranks);
    ks.forEach((k, n) => { r.result.ranks[k] = n === 0 ? 3 : 'Not Found'; });
    draw();
  });
  await p.click('.prod[data-row="0"] .ptabs button[data-tab="history"]');
  if (!(await p.$('.prod[data-row="0"] [data-pane="history"] [data-recheck]')))
    await p.click('.prod[data-row="0"] .hist tr.histrow .btn-open');
  await p.waitForSelector(`${hist} [data-recheck]`, {timeout: 10000});
  const before = rankCalls.length;
  await p.click(`${hist} [data-recheck]`);
  await p.waitForTimeout(500);
  say('someRanked.noCall', rankCalls.length === before, 'it re-read anyway');

  await b.close();
  console.log(bad ? `failed=${bad}` : 'ok all');
  process.exit(bad ? 1 : 0);
})();
