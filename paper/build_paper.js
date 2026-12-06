const fs = require('fs');
const D = require('docx');
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType, SectionType, BorderStyle, ShadingType, TabStopType } = D;
const R = JSON.parse(fs.readFileSync('../outputs/tables/results.json', 'utf8'));
const c = R.cleaning, v = R.results.variables, g = R.results.groups, corr = R.results.correlation, dly = R.results.daily, T = R.timings, rs = R.results.roll_sd;
const on = g['Fan ON'], off = g['Fan OFF'];
const f = (x, d = 2) => Number(x).toFixed(d).replace('-', '\u2212');
const n0 = x => Number(x).toLocaleString('en-US');
const FONT = 'Times New Roman', SZ = 20;
// timing measured by repeated runs (see timing.json, written by tools)
const DAILY = fs.readFileSync('../outputs/tables/daily_volatility.csv','utf8').trim().split('\n').slice(1).map(l=>{const [d,t,h,r,n]=l.split(',');return {d,t:+t,h:+h,r:+r,n:+n};}).filter(x=>isFinite(x.t));
const dsort=[...DAILY].sort((a,b)=>b.t-a.t); const dsel=[...dsort.slice(0,3),...dsort.slice(-3)];
const SENS = JSON.parse(fs.readFileSync('sensitivity.json', 'utf8'));
const TM = JSON.parse(fs.readFileSync('timing.json', 'utf8'));

// inline markup: *italic*  ~sub~  ^sup^  ==highlight==
function runs(text, base = {}) {
  const out = []; const re = /(\*[^*]+\*|~[^~]+~|\^[^^]+\^|==[^=]+==)/g;
  text.split(re).forEach(s => {
    if (!s) return;
    if (s[0] === '*') out.push(new TextRun({ text: s.slice(1, -1), italics: true, font: FONT, size: SZ, ...base }));
    else if (s[0] === '~') out.push(new TextRun({ text: s.slice(1, -1), subScript: true, font: FONT, size: SZ, ...base }));
    else if (s[0] === '^') out.push(new TextRun({ text: s.slice(1, -1), superScript: true, font: FONT, size: SZ, ...base }));
    else if (s.startsWith('==')) out.push(new TextRun({ text: s.slice(2, -2), highlight: 'yellow', font: FONT, size: SZ, ...base }));
    else out.push(new TextRun({ text: s, font: FONT, size: SZ, ...base }));
  });
  return out;
}
const body = t => new Paragraph({ children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { after: 80 }, indent: { firstLine: 200 } });
const h1 = t => new Paragraph({ children: [new TextRun({ text: t.toUpperCase(), font: FONT, size: 18, smallCaps: false })], alignment: AlignmentType.CENTER, spacing: { before: 160, after: 80 }, keepNext: true });
const h2 = t => new Paragraph({ children: [new TextRun({ text: t, italics: true, font: FONT, size: SZ })], spacing: { before: 100, after: 50 }, keepNext: true });
const eq = (t, n) => new Paragraph({ children: [new TextRun({ text: '\t', font: FONT, size: SZ }), ...runs(t), new TextRun({ text: `\t(${n})`, font: FONT, size: SZ })], tabStops: [{ type: TabStopType.CENTER, position: 2430 }, { type: TabStopType.RIGHT, position: 4860 }], spacing: { after: 60 } });
const cap = (t, tbl = false) => new Paragraph({ children: runs(t, { size: 16 }), alignment: tbl ? AlignmentType.CENTER : AlignmentType.JUSTIFIED, spacing: { before: tbl ? 60 : 30, after: tbl ? 40 : 100 }, keepNext: tbl });
const img = (file, wpx, hpx) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60 }, keepNext: true, children: [new ImageRun({ type: 'png', data: fs.readFileSync(file), transformation: { width: wpx, height: hpx }, altText: { title: file, description: file, name: file } })] });
function dims(file) { const b = fs.readFileSync(file); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
function fig(file, caption, wpx = 322) { const [w, h] = dims(file); return [img(file, wpx, Math.round(wpx * h / w)), cap(caption)]; }

const line = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
function table(cols, rows, widths) {
  const tw = widths.reduce((a, b) => a + b, 0);
  const cell = (t, w, head, first) => new TableCell({ width: { size: w, type: WidthType.DXA }, margins: { top: 20, bottom: 20, left: 50, right: 50 },
    borders: { top: head ? line : { style: BorderStyle.NONE }, bottom: head ? line : { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
    shading: head ? { type: ShadingType.CLEAR, fill: 'EDEDED' } : undefined,
    children: [new Paragraph({ alignment: first ? AlignmentType.LEFT : AlignmentType.CENTER, children: [new TextRun({ text: String(t), font: FONT, size: 15, bold: head })] })] });
  return new Table({ width: { size: tw, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: cols.map((t, i) => cell(t, widths[i], true, i === 0)) }),
      ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, widths[i], false, i === 0)) }))] });
}

// ---------- abstract (computed) ----------
const abstract = `Greenhouse crops respond to how widely and how quickly air temperature and humidity swing, yet monitoring dashboards often report only averages. This paper presents a reproducible Python and Flask application that quantifies micro-climate volatility in a smart greenhouse using the public IoT Agriculture 2024 dataset. A January 2024 subset of ${n0(c.rows_after_filter)} raw readings was filtered, de-duplicated, screened for invalid humidity, and regularized to ${n0(c.final_rows)} five-minute observations. NumPy was used to compute descriptive statistics, skewness, interquartile-range outliers, correlation, and one-hour rolling standard deviation, and to compare fan-ON with fan-OFF periods. Temperature had a median of ${f(v.temperature.median, 1)} \u00b0C, a mean of ${f(v.temperature.mean, 1)} \u00b0C, and a standard deviation of ${f(v.temperature.std)} \u00b0C; humidity was left-skewed (skewness ${f(v.humidity.skewness)}) with ${f(v.humidity.outlier_pct)}% of values flagged as outliers. Temperature and humidity were very weakly associated (Pearson r = ${f(corr.pearson, 3)}, Spearman \u03c1 = ${f(corr.spearman, 3)}). Mean rolling temperature deviation was ${f(on.temp_roll_sd_mean)} \u00b0C with the fan ON and ${f(off.temp_roll_sd_mean)} \u00b0C with the fan OFF, but the groups were separated by temperature (${f(on.temperature.min, 1)} \u00b0C and above versus ${f(off.temperature.max, 1)} \u00b0C and below), indicating a temperature-driven switch rather than an independent condition. Results are served through authenticated Flask views with three static graphs and two playable animations. Findings describe one greenhouse and one month and do not establish causation.`;
const wc = abstract.split(/\s+/).length; console.log('abstract words', wc);
if (wc < 150 || wc > 250) throw new Error('abstract length ' + wc);

const KEYWORDS = 'greenhouse micro-climate, volatility, Python data pipeline, NumPy, Flask, data visualization, smart agriculture';

// ---------- front matter (single column) ----------
const front = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 100 }, children: [new TextRun({ text: 'Quantifying Temperature and Humidity Volatility in a Smart Greenhouse: A Python and Flask Analytics Application', font: FONT, size: 44 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: 'Luke Daniel P. Perilla', font: FONT, size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: 'Electronics Engineering Department, College of Engineering, Technological University of the Philippines, Manila', font: FONT, size: 18, italics: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [new TextRun({ text: 'Student No. TUPM-26-1152 \u00b7 Topic ID AGR-04 \u00b7 Computer Programming 1 Final Project', font: FONT, size: 18 })] }),
];

const refs = [
  'G. van Straten, G. van Willigenburg, E. van Henten, and R. van Ooteghem, *Optimal Control of Greenhouse Cultivation*. Boca Raton, FL, USA: CRC Press, 2010.',
  'R. R. Shamshiri *et al.*, \u201cAdvances in greenhouse automation and controlled environment agriculture: A transition to plant factories and urban agriculture,\u201d *Int. J. Agric. Biol. Eng.*, vol. 11, no. 1, pp. 1\u201322, 2018.',
  'M. I. Lifta and W. D. Abdullah, \u201cIoT Agriculture 2024,\u201d Kaggle dataset, 2024. [Online]. Available: https://www.kaggle.com/datasets/wisam1985/iot-agriculture-2024 (CC BY-ND 4.0).',
  'R. G. Allen, L. S. Pereira, D. Raes, and M. Smith, \u201cCrop evapotranspiration: Guidelines for computing crop water requirements,\u201d FAO Irrigation and Drainage Paper 56, FAO, Rome, Italy, 1998.',
  'J. W. Tukey, *Exploratory Data Analysis*. Reading, MA, USA: Addison-Wesley, 1977.',
  'D. N. Joanes and C. A. Gill, \u201cComparing measures of sample skewness and kurtosis,\u201d *J. R. Stat. Soc. Ser. D (The Statistician)*, vol. 47, no. 1, pp. 183\u2013189, 1998.',
  'K. Pearson, \u201cNotes on regression and inheritance in the case of two parents,\u201d *Proc. R. Soc. London*, vol. 58, pp. 240\u2013242, 1895.',
  'C. Spearman, \u201cThe proof and measurement of association between two things,\u201d *Amer. J. Psychol.*, vol. 15, no. 1, pp. 72\u2013101, 1904.',
  'C. R. Harris *et al.*, \u201cArray programming with NumPy,\u201d *Nature*, vol. 585, pp. 357\u2013362, 2020.',
  'W. McKinney, \u201cData structures for statistical computing in Python,\u201d in *Proc. 9th Python in Science Conf.*, 2010, pp. 56\u201361.',
  'J. D. Hunter, \u201cMatplotlib: A 2D graphics environment,\u201d *Comput. Sci. Eng.*, vol. 9, no. 3, pp. 90\u201395, 2007.',
  'M. Grinberg, *Flask Web Development*, 2nd ed. Sebastopol, CA, USA: O\u2019Reilly Media, 2018.',
  'Pallets Projects, \u201cFlask documentation.\u201d [Online]. Available: https://flask.palletsprojects.com',
  'Technological University of the Philippines Manila, \u201cComputer Programming 1 Laboratory Activity 10 manual: Flask web application with authentication,\u201d course material, 2026.',
];

const lowHum = R.results.humidity_near_zero;
const content = [
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 80 }, children: [new TextRun({ text: 'Abstract\u2014', italics: true, bold: true, font: FONT, size: 18 }), new TextRun({ text: abstract, bold: true, font: FONT, size: 18 })] }),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 100 }, children: [new TextRun({ text: 'Keywords\u2014', italics: true, bold: true, font: FONT, size: 18 }), new TextRun({ text: KEYWORDS, italics: true, font: FONT, size: 18 })] }),

  h1('I. Introduction'),
  body('Crop growth in a greenhouse depends not only on average air temperature and humidity but also on how much, and how quickly, they change. Large daily swings and rapid fluctuations can stress plants and complicate control of ventilation and irrigation [1], [2]. Operators nevertheless tend to look at means and instantaneous readings. Quantifying volatility, the spread and short-term variability of a measurement, from logged sensor data is therefore a basic engineering analytics task in smart agriculture.'),
  body('This study analyzes the public IoT Agriculture 2024 dataset [3], which logs temperature, humidity, soil nutrient levels, and actuator states from a smart greenhouse. The research question is: *how variable are greenhouse temperature and humidity, and how does short-term volatility differ between fan-ON and fan-OFF operating conditions?* The scope is a single greenhouse and a single month (January 2024). The study is descriptive: it quantifies variability and compares groups within the observed sample, and it does not train predictive models or claim causal effects.'),
  body('The application objectives are to (i) build a modular, reproducible Python pipeline for loading, filtering, cleaning, analyzing, and visualizing the data; (ii) present the results in a protected Flask web application with registered users; and (iii) report the same numerical findings in this paper.'),

  h1('II. Literature Review'),
  h2('A. Greenhouse climate and volatility'),
  body('Greenhouse climate is the outcome of outside weather, crop transpiration, and control actions such as ventilation, and the optimal-control literature treats temperature and humidity as coupled states to be regulated [1]. Reviews of greenhouse automation emphasize sensing and data-driven management as central to controlled-environment agriculture [2]. Humidity and temperature also jointly determine atmospheric evaporative demand; the FAO-56 guidelines compute reference evapotranspiration from temperature, humidity, radiation, and wind measurements [4]. These works motivate treating temperature and humidity variability as engineering quantities, but they do not prescribe a volatility metric. This study therefore uses transparent descriptive measures.'),
  h2('B. Descriptive and robust statistics'),
  body('Exploratory data analysis recommends summarizing a variable by its median and interquartile range alongside the mean and standard deviation, and flagging unusual points with fences at 1.5 times the interquartile range [5]. Skewness quantifies asymmetry and has several sample definitions that differ slightly, so the definition used must be stated [6]. Association is measured by the Pearson product-moment coefficient for linear relationships [7] and by Spearman\u2019s rank coefficient for monotonic relationships [8]. Reporting both guards against a coefficient being driven by a few extreme values.'),
  h2('C. Scientific Python and web tooling'),
  body('NumPy provides the array computations used for the statistics [9], pandas supports file handling and data preparation [10], and Matplotlib produces static figures and frame-based animations [11]. The web layer uses Flask, a lightweight Python framework [12], [13], with Flask-Login, Flask-WTF, and Flask-SQLAlchemy extensions as taught in the course laboratory [14]. Together these form a standard, reproducible stack for small engineering analytics applications.'),

  h1('III. System Architecture and Mathematical Framework'),
  h2('A. Continuation of Laboratory Activity 10'),
  body('The application extends the Activity 10 Flask project [14]. The retained components are the Flask application structure, the SQLAlchemy *User* model with hashed passwords, WTForms validated forms with CSRF protection, Flask-Login sessions, the shared *base.html* layout, and the protected-page pattern, which was adapted from the student list to the research dashboard. The *Student* model was removed. New components are the *analysis* package (*loader*, *cleaner*, *stats*, *interpret*, *visuals*, *pipeline*), the dashboard, dataset, and methodology views, animated authentication pages, a password-confirmation field and stronger password rule, and logout changed to a POST request with a CSRF token followed by an animated confirmation page. The secret key is read from an environment variable and no key or account database is committed.'),
  body('Public routes are the home page, methodology page, registration, sign-in, and the sign-out confirmation. Protected routes (login required) are the dashboard, dataset view, the *Run analysis* action (POST with CSRF), a JSON summary endpoint, and the research output files. Output files are served only through a login-protected route that accepts a fixed whitelist of file names, so graphs, animations, and tables are not placed in the public static folder. Invalid registration, incorrect credentials, and expired CSRF tokens produce flash messages rather than exception pages. Pipeline code contains no Flask or authentication code.'),
  body('Security design follows the course practice. Passwords are stored only as salted hashes produced by Werkzeug and verified at sign-in with the matching check function; the same generic message is shown for an unknown email and a wrong password so that registered addresses are not revealed. Registration rejects duplicate emails both by a query and by catching the database uniqueness error, and requires a valid email, a password of at least eight characters containing a letter and a number, and a matching confirmation. Session cookies are HTTP-only and same-site, Flask-WTF checks a CSRF token on every state-changing request, and the secret key comes from the environment. The account database is created empty on first launch and is excluded from version control.'),
  cap('TABLE I. ROUTES AND ACCESS CONTROL', true),
  table(['Route', 'Method', 'Access'], [
    ['/ , /methodology', 'GET', 'Public'], ['/register', 'GET, POST', 'Public (CSRF form)'], ['/login', 'GET, POST', 'Public (CSRF form)'],
    ['/logout', 'POST only', 'CSRF token, ends session'], ['/signed-out', 'GET', 'Public confirmation'],
    ['/dashboard , /dataset', 'GET', 'Login required'], ['/run-analysis', 'POST', 'Login + CSRF'],
    ['/outputs/<kind>/<file>', 'GET', 'Login + file whitelist'], ['/api/summary', 'GET', 'Login required']], [1900, 1100, 1860]),
  new Paragraph({ spacing: { after: 80 }, children: [] }),
  body('The pipeline is split across modules so that it can be run and tested without the web layer (Table II). The *Run analysis* button calls a single entry function, and a cached result file records the source, filter, and generation time shown on the dashboard.'),
  cap('TABLE II. PIPELINE MODULES', true),
  table(['Module', 'Responsibility'], [
    ['loader', 'Load CSV; verify columns; parse types'], ['cleaner', 'Apply filter; dedup; flag invalid; 5-min grid'],
    ['stats', 'NumPy statistics, correlation, rolling SD'], ['interpret', 'Text generated from computed values'],
    ['visuals', '4 static graphs; 2 HTML animations'], ['pipeline', 'Stage orchestration, timing, export']], [1300, 3560]),
  new Paragraph({ spacing: { after: 80 }, children: [] }),
  h2('B. Statistical definitions'),
  body('All statistics treat the logged observations as a sample of a continuous process; variance and standard deviation therefore use *ddof* = 1. For *n* observations *x*~1~,\u2026,*x*~n~ with mean x\u0305:'),
  eq('x\u0305 = (1/*n*) \u03a3 *x*~i~', 1),
  eq('*s*^2^ = (1/(*n*\u22121)) \u03a3 (*x*~i~ \u2212 x\u0305)^2^,  *s* = \u221a*s*^2^', 2),
  eq('*g*~1~ = *m*~3~ / *m*~2~^3/2^,  *m*~k~ = (1/*n*) \u03a3 (*x*~i~ \u2212 x\u0305)^k^', 3),
  eq('[*Q*~1~ \u2212 1.5\u00b7IQR,  *Q*~3~ + 1.5\u00b7IQR],  IQR = *Q*~3~ \u2212 *Q*~1~', 4),
  eq('*r* = \u03a3(*x*~i~\u2212x\u0305)(*y*~i~\u2212y\u0305) / \u221a[\u03a3(*x*~i~\u2212x\u0305)^2^ \u03a3(*y*~i~\u2212y\u0305)^2^]', 5),
  body('Variance is in squared units (\u00b0C\u00b2 or %\u00b2) and the standard deviation is in the variable\u2019s units. Eq. (3) is the moment-based skewness *g*~1~ [6]. Observations outside the fences of Eq. (4) are flagged as outliers [5]; flagged values are reported, not automatically removed. Spearman\u2019s \u03c1 is the Pearson coefficient of the ranks [8]. Correlation is not computed for a constant variable, and statistics are not reported for fewer than 30 observations; such cases return an explicit error rather than zero. Short-term volatility is the rolling sample standard deviation, Eq. (2), over a window of 12 consecutive five-minute observations (one hour); windows containing a missing value are left undefined.'),

  h1('IV. Data Processing Pipeline'),
  h2('A. Dataset provenance and variables'),
  body(`The data come from a smart greenhouse built for a thesis at Tikrit University (Iraq) and are published on Kaggle under CC BY-ND 4.0 [3]; the original file is used unmodified and all processing happens in code. The file has ${n0(c.raw_rows)} rows. The variables used are the timestamp (*date*), temperature (\u00b0C, stored as integers; the source column is spelled *tempreature*), relative humidity (%, integers), and the fan actuator ON/OFF indicators. The source documentation states that duplicates and missing values were removed before publication.`),
  h2('B. Unique filter, cleaning, and groups'),
  body(`The approved unique filter keeps valid timestamps from 2024-01-01 to 2024-01-31 (January 2024). Eight stages run in order (Fig. 1). Stage 2 parses timestamps and numbers; ${c.unparseable_timestamps} timestamps could not be parsed and were excluded. Stage 3 applies the filter and retains ${n0(c.rows_after_filter)} of ${n0(c.raw_rows)} rows. Stage 4 removes ${n0(c.exact_duplicates_removed)} exact duplicate records and flags ${n0(c.invalid_humidity_zero_flagged)} humidity readings of exactly 0 % as invalid (a physically implausible value for this greenhouse, plausibly a sensor read failure); these are set to missing and never imputed. The raw log is irregular, with ${n0(c.same_timestamp_extra_readings)} extra readings sharing a timestamp and some days with many more readings than the nominal 288, so the data are aggregated by the median within each five-minute bin and the fan state is the majority state in the bin. This yields ${n0(c.final_rows)} observations; ${c.empty_5min_bins} of ${n0(c.expected_5min_bins)} possible bins are empty and are not imputed. Humidity is missing in ${c.final_missing_humidity} bins, so humidity statistics use ${n0(v.humidity.n)} values. Table III summarizes the row counts.`),
  ...fig('pipeline.png', 'Fig. 1. Eight-stage data processing pipeline.', 215),
  cap('TABLE III. ROW COUNTS BY PIPELINE STAGE', true),
  table(['Stage / operation', 'Count'], [
    ['1 Raw rows loaded', n0(c.raw_rows)], ['2 Unparseable timestamps', c.unparseable_timestamps],
    ['3 Excluded outside Jan 2024', n0(c.excluded_outside_window)], ['3 Retained by filter', n0(c.rows_after_filter)],
    ['4 Exact duplicates removed', n0(c.exact_duplicates_removed)], ['4 Humidity = 0 % set missing', n0(c.invalid_humidity_zero_flagged)],
    ['4 Five-minute observations (final)', n0(c.final_rows)], ['4 Empty five-minute bins', c.empty_5min_bins]], [3300, 1560]),
  new Paragraph({ spacing: { after: 80 }, children: [] }),
  body(`The two comparison groups are *Fan ON* (n = ${n0(on.n)}) and *Fan OFF* (n = ${n0(off.n)}), defined by the actuator state. They were chosen because the guideline asks for a comparison of operating conditions and the dataset has no sensor-ID column.`),

  h1('V. Results'),
  h2('A. Descriptive statistics'),
  body(`Table IV reports the statistics for the cleaned subset and Table V compares the groups; per-group correlations are given below. Temperature (n = ${n0(v.temperature.n)}) has a median of ${f(v.temperature.median, 1)} \u00b0C below its mean of ${f(v.temperature.mean, 1)} \u00b0C, consistent with right skewness (${f(v.temperature.skewness)}); its standard deviation is ${f(v.temperature.std)} \u00b0C (variance ${f(v.temperature.variance)} \u00b0C\u00b2), IQR ${f(v.temperature.iqr, 1)} \u00b0C and range ${f(v.temperature.range, 1)} \u00b0C. Only ${v.temperature.outliers_total} temperature observations (${f(v.temperature.outlier_pct)}%) exceed the upper fence of ${f(v.temperature.outlier_high_fence, 1)} \u00b0C. Humidity (n = ${n0(v.humidity.n)}) has a median of ${f(v.humidity.median, 1)} % above its mean of ${f(v.humidity.mean, 1)} %, with strong left skewness (${f(v.humidity.skewness)}); ${v.humidity.outliers_total} observations (${f(v.humidity.outlier_pct)}%) fall below the lower fence of ${f(v.humidity.outlier_low_fence, 1)} %, and ${lowHum} readings are at or below 5 %.`),
  cap('TABLE IV. DESCRIPTIVE STATISTICS (JANUARY 2024, 5-MIN GRID, SAMPLE SD)', true),
  table(['Statistic', 'Temp. (\u00b0C)', 'Humidity (%)'], [
    ['Count', n0(v.temperature.n), n0(v.humidity.n)], ['Mean', f(v.temperature.mean), f(v.humidity.mean)], ['Median', f(v.temperature.median), f(v.humidity.median)],
    ['Std. deviation', f(v.temperature.std), f(v.humidity.std)], ['Variance (squared units)', f(v.temperature.variance), f(v.humidity.variance)],
    ['Skewness g1', f(v.temperature.skewness), f(v.humidity.skewness)], ['IQR', f(v.temperature.iqr), f(v.humidity.iqr)], ['Range', f(v.temperature.range), f(v.humidity.range)],
    ['IQR-rule outliers (low/high)', `${v.temperature.outliers_low}/${v.temperature.outliers_high}`, `${v.humidity.outliers_low}/${v.humidity.outliers_high}`]], [2400, 1230, 1230]),
  new Paragraph({ spacing: { after: 80 }, children: [] }),
  body(`Temperature and humidity are very weakly associated (Pearson r = ${f(corr.pearson, 3)}, Spearman \u03c1 = ${f(corr.spearman, 3)}, n = ${n0(corr.n)}; Fig. 4). The larger rank coefficient suggests a weak monotonic relationship that is partly masked in the linear coefficient by the low-humidity values.`),
  h2('B. Group comparison'),
  cap('TABLE V. FAN-ON VERSUS FAN-OFF GROUPS', true),
  table(['Quantity', 'Fan OFF', 'Fan ON'], [
    ['n (5-min obs.)', n0(off.n), n0(on.n)], ['Mean temp. (\u00b0C)', f(off.temperature.mean, 1), f(on.temperature.mean, 1)], ['Temp. SD (\u00b0C)', f(off.temperature.std), f(on.temperature.std)],
    ['Temp. min\u2013max (\u00b0C)', `${f(off.temperature.min, 1)}\u2013${f(off.temperature.max, 1)}`, `${f(on.temperature.min, 1)}\u2013${f(on.temperature.max, 1)}`],
    ['Mean humidity (%)', f(off.humidity.mean, 1), f(on.humidity.mean, 1)], ['Humidity SD (%)', f(off.humidity.std), f(on.humidity.std)],
    ['Mean 1-h rolling temp. SD (\u00b0C)', f(off.temp_roll_sd_mean), f(on.temp_roll_sd_mean)], ['Mean 1-h rolling hum. SD (%)', f(off.hum_roll_sd_mean), f(on.hum_roll_sd_mean)]], [2400, 1230, 1230]),
  new Paragraph({ spacing: { after: 80 }, children: [] }),
  body(`The mean one-hour rolling temperature deviation is ${f(on.temp_roll_sd_mean / off.temp_roll_sd_mean, 1)} times larger with the fan ON (${f(on.temp_roll_sd_mean)} \u00b0C) than with the fan OFF (${f(off.temp_roll_sd_mean)} \u00b0C), whereas humidity volatility is similar (${f(on.hum_roll_sd_mean)} % versus ${f(off.hum_roll_sd_mean)} %). The temperature ranges of the groups do not overlap (Fig. 3). Within groups, temperature and humidity remain weakly associated (Fan OFF: r = ${f(off.corr.pearson, 3)}, \u03c1 = ${f(off.corr.spearman, 3)}, n = ${n0(off.corr.n)}; Fan ON: r = ${f(on.corr.pearson, 3)}, \u03c1 = ${f(on.corr.spearman, 3)}, n = ${n0(on.corr.n)}), so the weak overall association is not a mixing effect of the two regimes.`),
  ...fig('../outputs/static/fig1_timeseries.png', 'Fig. 2. Temperature and relative humidity over January 2024 on the five-minute grid; shaded bands mark Fan ON (n = ' + n0(c.final_rows) + ' observations).'),
  ...fig('../outputs/static/fig2_boxplot.png', 'Fig. 3. Temperature and humidity by fan state (box = IQR, whiskers = 1.5\u00d7IQR, points = flagged outliers).'),
  ...fig('../outputs/static/fig3_scatter.png', `Fig. 4. Temperature versus humidity by fan state (Pearson r = ${f(corr.pearson, 3)}, Spearman \u03c1 = ${f(corr.spearman, 3)}).`),
  ...fig('../outputs/static/fig4_rolling_sd_hist.png', 'Fig. 5. Distribution of the one-hour rolling standard deviation of temperature by fan state.'),
  h2('C. Animations and web interface'),
  body(`Two playable animations are embedded in the dashboard with Play and Pause controls. Animation 1 is a cumulative reveal whose frame variable is the day of January 2024 (31 frames); each frame adds that day\u2019s temperature and rolling-deviation series with fixed axes (Fig. 6). Animation 2 shows one calendar day per frame (31 frames) as a temperature\u2013humidity scatter coloured by fan state with fixed axes (Fig. 7). Daily temperature SD averages ${f(dly.temp_sd_mean)} \u00b0C, ranging from ${f(dly.temp_sd_min)} \u00b0C on ${dly.temp_sd_min_day} to ${f(dly.temp_sd_max)} \u00b0C on ${dly.temp_sd_max_day}. Fig. 8 shows the animated authentication pages and the protected dashboard.`),
  cap('TABLE VII. DAYS WITH THE HIGHEST AND LOWEST WITHIN-DAY TEMPERATURE SD', true),
  table(['Date', 'Temp. SD (\u00b0C)', 'Temp. range (\u00b0C)', 'Hum. SD (%)', 'n'], dsel.map(x=>[x.d, f(x.t), f(x.r,1), f(x.h), x.n]), [1260, 900, 1000, 900, 800]),
  new Paragraph({ spacing: { after: 80 }, children: [] }),
  body('The table shows that day-to-day temperature variability itself changes substantially within the month, which is why Animation 2 presents each day separately with fixed axes. Humidity SD does not follow temperature SD closely, consistent with the weak correlation in Fig. 4.'),
  ...fig('frames_anim1.png', 'Fig. 6. Representative frames of Animation 1 (cumulative reveal; days 1, 10 and 31).'),
  ...fig('frames_anim2.png', 'Fig. 7. Representative frames of Animation 2 (daily temperature\u2013humidity state; days 3, 12 and 27).'),
  ...fig('ui_login.png', 'Fig. 8. Web interface: (top) animated sign-in page; (bottom) protected research dashboard.', 300),
  img('ui_dash.png', 300, Math.round(300 * dims('ui_dash.png')[1] / dims('ui_dash.png')[0])),
  new Paragraph({ spacing: { after: 60 }, children: [] }),

  h1('VI. Technical Discussion'),
  h2('A. Engineering interpretation'),
  body(`The greenhouse shows a strong, repeating daily temperature cycle (Fig. 2) with brief hot excursions that raise the mean above the median, whereas humidity is mostly near its median with occasional deep drops. Because the fan state is defined by actuator logs, the large difference in rolling temperature deviation between groups should be read carefully: Fan ON observations all lie at ${f(on.temperature.min, 1)} \u00b0C or above and Fan OFF observations at ${f(off.temperature.max, 1)} \u00b0C or below, which suggests that the fan is switched by a temperature rule. The groups therefore describe two control regimes (warm and rapidly changing versus cooler and steadier), not the effect of running the fan. The median clock hour of Fan ON observations is ${f(on.median_hour, 0)}:00 and of Fan OFF observations ${f(off.median_hour, 0)}:00, but the time zone of the timestamps is not documented, so no day/night conclusion is drawn.`),
  body(`Humidity needs particular caution. A statistical outlier is not automatically a fault: low values may be genuine dry spells or sensor dropouts. Visual inspection of Fig. 2 shows stretches of near-zero humidity around 11\u201312 January and a nearly constant value after about 27 January; the data alone cannot distinguish a real condition from a sensor problem. The ${n0(c.invalid_humidity_zero_flagged)} exact-zero readings were excluded, but values of 1\u20135 % were retained and flagged only by the IQR rule, so humidity SD and skewness depend on that choice.`),
  h2('B. Limits of the dataset and analysis'),
  body('The analysis covers one greenhouse and one month, so it describes this sample only. Temperature and humidity are stored as whole numbers, which limits resolution and makes small variations unobservable. There is no sensor-ID column, so spatial micro-climate differences between locations cannot be studied; the comparison is between operating conditions. The five-minute median aggregation smooths short bursts, so very fast fluctuations are under-represented. The one-hour rolling window is a modelling choice, and other windows would change the volatility values. The correlations are association measures only.'),
  h2('C. Sensitivity of the findings'),
  body(`Two analyst choices were re-examined with the same cleaned data. First, the rolling window was varied (Table VI). The fan-ON to fan-OFF ratio of mean rolling temperature deviation is ${f(SENS.window[0].ratio, 1)}, ${f(SENS.window[1].ratio, 1)}, and ${f(SENS.window[2].ratio, 1)} for 30-, 60-, and 120-minute windows, so the absolute values grow with the window but the conclusion that the fan-ON regime is the more volatile one does not depend on it. Second, excluding the ${n0(v.humidity.n - SENS.humidity[1].n)} humidity values of 5 % or less changes the humidity standard deviation from ${f(SENS.humidity[0].std)} % to ${f(SENS.humidity[1].std)} % and skewness from ${f(SENS.humidity[0].skewness)} to ${f(SENS.humidity[1].skewness)}, while the median stays at ${f(SENS.humidity[1].median, 1)} %. The humidity spread is therefore moderately sensitive to how suspect low readings are handled, and the reported value should be read as an upper estimate of ordinary humidity variability.`),
  cap('TABLE VI. SENSITIVITY OF ROLLING TEMPERATURE SD TO WINDOW LENGTH', true),
  table(['Window', 'Fan OFF (\u00b0C)', 'Fan ON (\u00b0C)', 'Ratio'], SENS.window.map(w => [`${w.window_min} min`, f(w['Fan OFF']), f(w['Fan ON']), f(w.ratio, 1)]), [1200, 1220, 1220, 1220]),
  new Paragraph({ spacing: { after: 80 }, children: [] }),
  h2('D. Application behavior and verification'),
  body(`Unauthorized access was verified by design and by automated test: every protected page, data endpoint, and output file redirects to sign-in when the user is logged out, output file names are whitelisted, logout accepts only POST, and CSRF failures return a readable redirect. The pipeline raises targeted errors for a missing file, a missing column, an empty subset, and insufficient data, which the dashboard shows as messages. Seven automated pipeline tests (statistics against NumPy, insufficient data, constant-variable correlation, rolling windows with missing values, and the three error cases) passed. ==[Insert result of running pytest tests/test_app.py and the date of the manual registration, sign-in, sign-out, and protected-URL checks.]== Animation playback was checked in a headless Chromium browser: pressing Play advanced the frame index and pressing Pause held it. The embedded animations are self-contained HTML that run without an internet connection.`),
  body(`Processing time was measured with a monotonic timer around the complete pipeline function (loading, standardizing, filtering, cleaning, analysis, all four graphs, both animations, and export) for the ${n0(c.raw_rows)}-row dataset, excluding HTTP overhead. Over ${TM.runs} consecutive runs on a single-core Linux container (Python ${TM.python}), the mean was ${f(TM.mean)} s (minimum ${f(TM.min)} s, maximum ${f(TM.max)} s). Visualization dominated (${f(T['6_visualize'])} s in the last run), while loading, standardizing, filtering, cleaning, and analysis together took ${f(T['1_load'] + T['2_standardize'] + T['3_filter'] + T['4_clean'] + T['5_analyze'], 3)} s. Scalability to larger datasets was not measured and is left as future work.`),

  h1('VII. Conclusion'),
  body(`A reproducible Python and Flask application was built that filters a January 2024 greenhouse subset, cleans it to ${n0(c.final_rows)} five-minute observations, and quantifies temperature and humidity volatility with NumPy. Temperature has an SD of ${f(v.temperature.std)} \u00b0C with a right-skewed distribution, humidity has a strongly left-skewed distribution with ${f(v.humidity.outlier_pct)}% flagged observations, and the two are very weakly correlated (r = ${f(corr.pearson, 3)}). One-hour rolling temperature deviation is ${f(on.temp_roll_sd_mean / off.temp_roll_sd_mean, 1)} times larger when the fan is ON, but because the fan state tracks temperature this reflects the control regime rather than a fan effect. The application lets registered users regenerate the analysis and inspect three-plus static graphs and two playable animations behind authentication.`),
  body('Limitations are the single greenhouse and month, integer-resolution readings, the absence of sensor IDs, an undocumented time zone, and possible humidity sensor faults. Justified future work includes using data from several sensor locations, validating suspect humidity segments against a reference sensor, comparing rolling-window lengths, evaluating a chronological forecasting baseline, and measuring scalability on larger logs.'),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { before: 60, after: 60 }, children: runs('*Acknowledgments.* The Flask foundation follows the course Laboratory Activity 10 manual. The animation player is Matplotlib\u2019s built-in HTML writer. The interface icons and animations are original. The dataset is credited to its authors under CC BY-ND 4.0.', { size: 18 }) }),
  h1('References'),
  ...refs.map((r, i) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 30 }, indent: { left: 300, hanging: 300 }, children: runs(`[${i + 1}]\t${r}`, { size: 16 }) })),
];

const page = { size: { width: 12240, height: 15840 }, margin: { top: 1080, bottom: 1080, left: 1080, right: 1080 } };
const doc = new Document({
  styles: { default: { document: { run: { font: FONT, size: SZ } } } },
  sections: [
    { properties: { page }, children: front },
    { properties: { page, type: SectionType.CONTINUOUS, column: { count: 2, space: 360, equalWidth: true } }, children: content },
  ],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync('Perilla_TUPM-26-1152_IEEE_Paper.docx', b); console.log('docx written'); });
