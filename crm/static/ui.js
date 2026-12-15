export const $ = (id) => document.getElementById(id);
export let language = localStorage.getItem("crm.language") === "fa" ? "fa" : "en";

const fa = {
  "Overview":"نمای کلی","Inbox":"صندوق پیام","Customers":"مشتریان","Leads":"سرنخ‌ها",
  "Tasks":"وظایف","Tickets":"درخواست‌های پشتیبانی","Orders":"سفارش‌ها","Products":"محصولات",
  "Knowledge base":"پایگاه دانش","Settings":"تنظیمات","Team":"تیم","Audit log":"گزارش فعالیت",
  "Sign in":"ورود","Create account":"ساخت حساب","Sign out":"خروج","Password":"رمز عبور",
  "Email":"ایمیل","Name":"نام","Workspace":"فضای کاری","Create workspace":"ایجاد فضای کاری",
  "No workspaces yet":"هنوز فضای کاری ندارید","Workspace name":"نام فضای کاری","Language":"زبان",
  "Account":"حساب کاربری","Toggle theme":"تغییر پوسته","Search":"جستجو","Next":"بعدی","Previous":"قبلی",
  "Save":"ذخیره","Cancel":"لغو","Edit":"ویرایش","Add":"افزودن","No records found.":"رکوردی یافت نشد.",
  "Open conversations":"گفتگوهای باز","Open leads":"سرنخ‌های باز","Open tickets":"تیکت‌های باز",
  "Open tasks":"وظایف باز","Active products":"محصولات فعال","Inbound messages":"پیام‌های ورودی",
  "Agent replies":"پاسخ کارشناسان","AI drafts":"پیش‌نویس‌های هوش مصنوعی","AI tokens":"توکن‌های هوش مصنوعی",
  "Sales pipeline":"خط فروش","Orders by currency":"سفارش‌ها به تفکیک ارز",
  "Stage":"مرحله","Count":"تعداد","Currency":"ارز","Total":"مجموع","Status":"وضعیت",
  "Enable website chat":"فعال‌کردن گفتگوی وب","Enable AI drafts":"فعال‌کردن پیش‌نویس هوش مصنوعی",
  "Website chat":"گفتگوی وب","Support":"پشتیبانی","Your name":"نام شما","Start chat":"شروع گفتگو",
  "Message":"پیام","Send":"ارسال","Reply":"پاسخ","Internal note":"یادداشت داخلی","Customer":"مشتری",
  "Agent":"کارشناس","Date":"تاریخ","Select a conversation":"یک گفتگو انتخاب کنید",
  "Assignment":"مسئول","Unassigned":"بدون مسئول","Pause AI (human handoff)":"توقف هوش مصنوعی (ارجاع به کارشناس)",
  "AI draft":"پیش‌نویس هوش مصنوعی","Generate draft":"تولید پیش‌نویس","Use draft":"استفاده از پیش‌نویس",
  "Load older messages":"بارگیری پیام‌های قدیمی‌تر","All statuses":"همه وضعیت‌ها",
  "open":"باز","waiting":"در انتظار","closed":"بسته","new":"جدید","qualified":"واجد شرایط",
  "proposal":"پیشنهاد","won":"موفق","lost":"ناموفق","pending":"در صف","processing":"در حال پردازش",
  "ready":"آماده","failed":"ناموفق","in_progress":"در حال بررسی","resolved":"حل‌شده",
  "confirmed":"تأییدشده","fulfilled":"انجام‌شده","canceled":"لغوشده","normal":"عادی","high":"بالا","low":"پایین",
  "Upload a document":"بارگذاری سند","Upload":"بارگذاری","File":"فایل","Published":"منتشرشده",
  "Publish":"انتشار","Unpublish":"لغو انتشار","Reprocess":"پردازش دوباره","Delete":"حذف",
  "Search knowledge":"جستجو در دانش","No matching published sources.":"منبع منتشرشده‌ای یافت نشد.",
  "Import products":"درون‌ریزی محصولات","Read columns":"خواندن ستون‌ها","Preview import":"پیش‌نمایش درون‌ریزی",
  "Confirm import":"تأیید درون‌ریزی","Import history":"تاریخچه درون‌ریزی","Allow partial import":"اجازه درون‌ریزی جزئی",
  "SKU":"شناسه کالا","Price":"قیمت","Stock":"موجودی","Active":"فعال","Category":"دسته‌بندی",
  "Description":"توضیحات","Archive":"بایگانی","Title":"عنوان","Reference":"مرجع",
  "Priority":"اولویت","Due":"سررسید","Completed":"انجام‌شده","Notes":"یادداشت‌ها","Timeline":"خط زمانی",
  "Team members":"اعضای تیم","Role":"نقش","Action":"عملیات","Saved.":"ذخیره شد.",
  "Loading…":"در حال بارگیری…","Create":"ایجاد","Manage store":"مدیریت فروشگاه","On":"فعال","Off":"غیرفعال",
  "Yes":"بله","No":"خیر","Overview of your workspace activity.":"نمایی از فعالیت فضای کاری شما.",
  "Run your store from one workspace":"فروشگاه خود را از یک فضای کاری مدیریت کنید",
  "Manage conversations, customer relationships, products, and store knowledge in Smart CRM.":"گفتگوها، روابط مشتریان، محصولات و دانش فروشگاه را در Smart CRM مدیریت کنید.",
  "Contact store support":"تماس با پشتیبانی فروشگاه","AI provider configuration is required.":"ارائه‌دهنده هوش مصنوعی باید پیکربندی شود.",
  "Review the draft and its sources before sending.":"پیش از ارسال، پیش‌نویس و منابع آن را بررسی کنید.",
  "Human help recommended.":"ارجاع به کارشناس توصیه می‌شود.",
  "Automations":"خودکارسازی","Integrations":"یکپارچه‌سازی‌ها","Analytics":"تحلیل‌ها",
  "Message history":"تاریخچه پیام‌ها","No messages yet.":"هنوز پیامی وجود ندارد.",
  "Version":"نسخه","Upload new version":"بارگذاری نسخه جدید","Export customer data":"خروجی اطلاعات مشتری",
  "Delete customer":"حذف مشتری","Retry":"تلاش دوباره","Refresh":"تازه‌سازی",
  "Remove":"حذف","Invitations":"دعوت‌نامه‌ها","Invite a team member":"دعوت از عضو تیم",
  "Expires":"انقضا","Revoke":"لغو دعوت","Create invitation":"ایجاد دعوت‌نامه","Invitation link":"پیوند دعوت‌نامه",
  "Share this one-time link privately with the invitee.":"این پیوند یک‌بارمصرف را خصوصی با فرد دعوت‌شده به اشتراک بگذارید.",
  "Workspace invitation":"دعوت به فضای کاری","Accept invitation":"پذیرش دعوت‌نامه",
  "owner":"مالک","admin":"مدیر","sales":"فروش","support":"پشتیبانی","accepted":"پذیرفته‌شده","revoked":"لغوشده",
  "Create workflow":"ایجاد گردش‌کار","Edit workflow":"ویرایش گردش‌کار","Task to create":"وظیفه‌ای که ایجاد می‌شود",
  "Trigger":"رویداد آغازگر","Delay in minutes":"تأخیر به دقیقه","Enabled":"فعال","Require approval":"نیازمند تأیید",
  "Run history":"تاریخچه اجرا","Scheduled":"زمان‌بندی‌شده","Approve":"تأیید","approval":"در انتظار تأیید",
  "queued":"در صف","sending":"در حال ارسال","sent":"پذیرفته‌شده توسط ارائه‌دهنده","unknown":"نامشخص",
  "completed":"تکمیل‌شده","preview":"پیش‌نمایش","applied":"اعمال‌شده","valid rows":"ردیف معتبر",
  "products imported":"محصول درون‌ریزی شد","Row":"ردیف","Error":"خطا","Create a customer first.":"ابتدا یک مشتری ایجاد کنید.",
  "Verify your email":"تأیید ایمیل","Reset password":"بازیابی رمز عبور","Resend verification":"ارسال دوباره پیوند تأیید",
  "Set a new password":"تنظیم رمز عبور جدید","New password":"رمز عبور جدید","Request link":"درخواست پیوند",
  "Verify":"تأیید","Check your email for a verification link.":"ایمیل خود را برای دریافت پیوند تأیید بررسی کنید.",
  "Email verified. Sign in to continue.":"ایمیل تأیید شد. برای ادامه وارد شوید.",
  "Password changed. Sign in with your new password.":"رمز تغییر کرد. با رمز عبور جدید وارد شوید.",
  "Connect":"اتصال","Verify connection":"بررسی اتصال","Disconnect":"قطع اتصال","Last verified":"آخرین بررسی",
  "connected":"متصل","disconnected":"قطع‌شده","unconfigured":"پیکربندی‌نشده","error":"خطا",
  "Date range":"بازه زمانی","Apply":"اعمال","7 days":"۷ روز","14 days":"۱۴ روز","30 days":"۳۰ روز","90 days":"۹۰ روز",
  "New conversations":"گفتگوهای جدید","Conversations with replies":"گفتگوهای پاسخ‌داده‌شده",
  "Median first reply (seconds)":"میانه زمان اولین پاسخ (ثانیه)",
  "Human handoff events":"ارجاع‌ها به کارشناس","Ticket resolution events":"رویدادهای حل تیکت",
  "Daily inbound messages":"پیام‌های ورودی روزانه","Daily activity":"فعالیت روزانه",
  "No inbound messages in this period.":"در این بازه پیام ورودی وجود ندارد.",
  "Date ranges use UTC and include today.":"بازه‌ها بر اساس ساعت جهانی هستند و امروز را در بر می‌گیرند."
};

export const t = (text) => language === "fa" ? fa[text] || text : text;
export const num = (value) => new Intl.NumberFormat(language === "fa" ? "fa-IR" : "en-US").format(value);
export const date = (value) => value ? new Intl.DateTimeFormat(language === "fa" ? "fa-IR" : "en-US", {
  dateStyle: "medium", timeStyle: "short"
}).format(new Date(value)) : "—";

export function setLanguage(value) {
  language = value;
  localStorage.setItem("crm.language", value);
  document.documentElement.lang = value;
  document.documentElement.dir = value === "fa" ? "rtl" : "ltr";
}

export function toggleTheme() {
  const value = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  localStorage.setItem("crm.theme", value);
  document.documentElement.dataset.theme = value;
}
document.documentElement.dataset.theme = localStorage.getItem("crm.theme") ||
  (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
setLanguage(language);

export function el(tag, attrs = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === false || value === undefined || value === null) continue;
    if (key === "class") element.className = value;
    else if (value === true) element.setAttribute(key, "");
    else element.setAttribute(key, value);
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined && child !== false) element.append(child);
  }
  return element;
}

export function button(label, action, attrs = {}) {
  const item = el("button", {type:"button",...attrs}, t(label));
  if (action) item.addEventListener("click", action);
  return item;
}

export const card = (...children) => el("section", {class:"card"}, children);
export const note = (message) => el("p", {class:"muted"}, t(message));

export function input(name, label, value = "", attrs = {}) {
  const control = el("input", {name,value,...attrs});
  return el("label", {class:"field"}, t(label), control);
}
export function textArea(name, label, value = "", attrs = {}) {
  return el("label", {class:"field"}, t(label), el("textarea",{name,...attrs},value));
}
export function select(name,label,options,value,attrs={}) {
  const control = el("select",{name,...attrs},options.map(([key,text]) => el("option",{value:key},t(text))));
  control.value = value ?? "";
  return el("label",{class:"field"},t(label),control);
}
export function check(name,label,value = false,attrs={}) {
  return el("label",{class:"check"},el("input",{type:"checkbox",name,checked:value,...attrs}), t(label));
}
export function status(node, message, error=false) {
  node.textContent = message ? t(message) : "";
  node.classList.toggle("error",error);
}
export function form(fields,label,submit) {
  const action = button(label,null,{type:"submit",class:"primary"});
  const message = el("p",{class:"status",role:"status",hidden:true});
  const element = el("form",{class:"form"}, fields, action, message);
  element.addEventListener("submit", async event => {
    event.preventDefault();
    if (action.disabled) return;
    action.disabled = true;
    message.hidden = true;
    try { await submit(new FormData(element),element); }
    catch (error) { message.hidden = false; status(message,error.message,true); }
    finally { action.disabled = false; }
  });
  return element;
}
export function table(headers, rows) {
  if (!rows.length) return note("No records found.");
  const head = el("thead",{},el("tr",{},headers.map((value) => el("th",{scope:"col"},t(value)))));
  const body = el("tbody",{},rows.map((row) => el("tr",{},row.map((value) => el("td",{},value === "" ? "—" : value)))));
  return el("div",{class:"table-scroll"},el("table",{},head,body));
}
export function modal(title, body) {
  const dialog = el("dialog",{},el("div",{class:"action-row"},el("h2",{},t(title)),
    button("Cancel",() => dialog.close())),body);
  document.body.append(dialog);
  dialog.addEventListener("close",() => dialog.remove(),{once:true});
  dialog.showModal();
  return dialog;
}
export async function api(path, {method="GET",data,headers={}}={}) {
  const options = {method,headers:{...headers}};
  if (!["GET","HEAD"].includes(method)) {
    if (data instanceof FormData) options.body = data;
    else {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(data ?? {});
    }
  }
  const response = await fetch(path,options);
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const error = new Error(payload.detail || "Request failed");
    error.status = response.status;
    throw error;
  }
  return response.json();
}
export const value = (data,key) => String(data.get(key) ?? "");
export const values = (data) => Object.fromEntries(data);
