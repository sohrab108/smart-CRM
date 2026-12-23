export const $ = (id) => document.getElementById(id);

const fa = {
  "Overview":"داشبورد","Inbox":"Inbox","Customers":"مشتریان","Leads":"Leadها",
  "Tasks":"تسک‌ها","Tickets":"تیکت‌ها","Orders":"سفارش‌ها","Products":"محصولات",
  "Knowledge base":"پایگاه دانش","Settings":"تنظیمات","Team":"تیم","Audit log":"لاگ فعالیت‌ها",
  "Sign in":"ورود","Create account":"ساخت حساب","Sign out":"خروج","Password":"رمز عبور",
  "Email":"ایمیل","Name":"نام","Workspace":"فضای کاری","Create workspace":"ایجاد فضای کاری",
  "No workspaces yet":"هنوز فضای کاری ندارید","Workspace name":"نام فضای کاری","Language":"زبان",
  "Account":"حساب کاربری","Toggle theme":"تغییر تم","Search":"جستجو","Next":"بعدی","Previous":"قبلی",
  "Save":"ذخیره","Cancel":"لغو","Edit":"ویرایش","Add":"افزودن","No records found.":"رکوردی یافت نشد.",
  "Open conversations":"گفتگوهای باز","Open leads":"Leadهای باز","Open tickets":"تیکت‌های باز",
  "Open tasks":"تسک‌های باز","Active products":"محصولات فعال","Inbound messages":"پیام‌های ورودی",
  "Agent replies":"پاسخ کارشناسان","AI drafts":"پاسخ‌های پیشنهادی AI","AI tokens":"توکن‌های AI",
  "Sales pipeline":"Pipeline فروش","Orders by currency":"سفارش‌ها به تفکیک ارز",
  "Stage":"مرحله","Count":"تعداد","Currency":"ارز","Total":"مجموع","Status":"وضعیت",
  "Enable website chat":"فعال‌کردن گفتگوی وب","Enable AI drafts":"فعال‌کردن پاسخ پیشنهادی AI",
  "Website chat":"گفتگوی وب","Support":"پشتیبانی","Your name":"نام شما","Start chat":"شروع گفتگو",
  "Message":"پیام","Send":"ارسال","Reply":"پاسخ","Internal note":"یادداشت داخلی","Customer":"مشتری",
  "Agent":"کارشناس","Date":"تاریخ","Select a conversation":"یک گفتگو انتخاب کنید",
  "Assignment":"مسئول","Unassigned":"بدون مسئول","Pause AI (human handoff)":"توقف AI (ارجاع به کارشناس)",
  "AI draft":"پاسخ پیشنهادی AI","Generate draft":"تولید پاسخ با AI","Use draft":"استفاده از پاسخ پیشنهادی",
  "AI provider rate or daily quota exceeded. Try again later or reply manually.":"سهمیه یا محدودیت درخواست هوش مصنوعی پر شده است. کمی بعد دوباره تلاش کنید یا دستی پاسخ دهید.",
  "AI provider access denied. Ask the administrator to check the API key and permissions.":"دسترسی به هوش مصنوعی رد شد. از مدیر بخواهید کلید API و مجوزها را بررسی کند.",
  "AI provider temporarily unavailable. Try again later or reply manually.":"سرویس هوش مصنوعی موقتاً در دسترس نیست. کمی بعد دوباره تلاش کنید یا دستی پاسخ دهید.",
  "This workspace reached its UTC daily draft limit":"سقف روزانه پیش‌نویس هوش مصنوعی این فضای کاری پر شده است. بعد از شروع روز جدید UTC دوباره تلاش کنید.",
  "The AI provider did not return a usable draft":"هوش مصنوعی پاسخ معتبری تولید نکرد. دوباره تلاش کنید یا دستی پاسخ دهید.",
  "Load older messages":"بارگیری پیام‌های قدیمی‌تر","All statuses":"همه وضعیت‌ها",
  "open":"باز","waiting":"در انتظار","closed":"بسته","new":"جدید","qualified":"واجد شرایط",
  "proposal":"پیشنهاد","won":"موفق","lost":"ناموفق","pending":"در صف","processing":"در حال پردازش",
  "ready":"آماده","failed":"ناموفق","in_progress":"در حال بررسی","resolved":"حل‌شده",
  "confirmed":"تأییدشده","fulfilled":"انجام‌شده","canceled":"لغوشده","normal":"عادی","high":"بالا","low":"پایین",
  "Upload a document":"Upload سند","Upload":"Upload","File":"فایل","Published":"منتشرشده",
  "Publish":"انتشار","Unpublish":"لغو انتشار","Reprocess":"پردازش دوباره","Delete":"حذف",
  "Search knowledge":"جستجو در پایگاه دانش","No matching published sources.":"منبع منتشرشده‌ای یافت نشد.",
  "Import products":"Import محصولات","Read columns":"خواندن ستون‌ها","Preview import":"پیش‌نمایش Import",
  "Confirm import":"تأیید Import","Import history":"تاریخچه Import","Allow partial import":"Import ردیف‌های معتبر (حتی در صورت وجود خطا)",
  "SKU":"SKU","Price":"قیمت","Stock":"موجودی","Active":"فعال","Category":"دسته‌بندی",
  "Description":"توضیحات","Archive":"آرشیو","Title":"عنوان","Reference":"مرجع",
  "Priority":"اولویت","Due":"مهلت انجام","Completed":"انجام‌شده","Notes":"یادداشت‌ها","Timeline":"تاریخچه",
  "Team members":"اعضای تیم","Role":"نقش","Action":"عملیات","Saved.":"ذخیره شد.",
  "Loading…":"در حال بارگیری…","Create":"ایجاد","Manage store":"مدیریت فروشگاه","On":"فعال","Off":"غیرفعال",
  "Yes":"بله","No":"خیر","Overview of your workspace activity.":"نمایی از فعالیت فضای کاری شما.",
  "Run your store from one workspace":"فروشگاه خود را از یک فضای کاری مدیریت کنید",
  "Manage conversations, customer relationships, products, and store knowledge in Smart CRM.":"گفتگوها، روابط مشتریان، محصولات و دانش فروشگاه را در Smart CRM مدیریت کنید.",
  "Contact store support":"تماس با پشتیبانی فروشگاه","AI provider configuration is required.":"ابتدا سرویس AI را تنظیم کنید.",
  "Review the draft and its sources before sending.":"پیش از ارسال، پیش‌نویس و منابع آن را بررسی کنید.",
  "Human help recommended.":"ارجاع به کارشناس توصیه می‌شود.",
  "Automations":"Automation","Integrations":"اتصال سرویس‌ها","Analytics":"گزارش‌ها",
  "Message history":"تاریخچه پیام‌ها","No messages yet.":"هنوز پیامی وجود ندارد.",
  "Version":"نسخه","Upload new version":"Upload نسخه جدید","Export customer data":"Export اطلاعات مشتری",
  "Delete customer":"حذف مشتری","Retry":"تلاش دوباره","Refresh":"Refresh",
  "Remove":"حذف","Invitations":"دعوت‌نامه‌ها","Invite a team member":"دعوت از عضو تیم",
  "Expires":"انقضا","Revoke":"لغو دعوت","Create invitation":"ایجاد دعوت‌نامه","Invitation link":"لینک دعوت",
  "Share this one-time link privately with the invitee.":"این پیوند یک‌بارمصرف را خصوصی با فرد دعوت‌شده به اشتراک بگذارید.",
  "Workspace invitation":"دعوت به فضای کاری","Accept invitation":"پذیرش دعوت‌نامه",
  "owner":"مالک","admin":"مدیر","sales":"فروش","support":"پشتیبانی","accepted":"پذیرفته‌شده","revoked":"لغوشده",
  "Create workflow":"ساخت Workflow","Edit workflow":"ویرایش Workflow","Task to create":"تسک موردنظر",
  "Trigger":"Trigger","Delay in minutes":"تأخیر به دقیقه","Enabled":"فعال","Require approval":"نیازمند تأیید",
  "Run history":"تاریخچه اجرا","Scheduled":"زمان‌بندی‌شده","Approve":"تأیید","approval":"در انتظار تأیید",
  "queued":"در صف","sending":"در حال ارسال","sent":"پذیرفته‌شده توسط ارائه‌دهنده","unknown":"نامشخص",
  "completed":"تکمیل‌شده","preview":"پیش‌نمایش","applied":"اعمال‌شده","valid rows":"ردیف معتبر",
  "products imported":"محصول Import شد","Row":"ردیف","Error":"خطا","Create a customer first.":"ابتدا یک مشتری ایجاد کنید.",
  "Verify your email":"تأیید ایمیل","Reset password":"بازیابی رمز عبور","Resend verification":"ارسال دوباره لینک تأیید",
  "Set a new password":"تنظیم رمز عبور جدید","New password":"رمز عبور جدید","Request link":"درخواست لینک",
  "Verify":"تأیید","Check your email for a verification link.":"ایمیل خود را برای دریافت پیوند تأیید بررسی کنید.",
  "Email verified. Sign in to continue.":"ایمیل تأیید شد. برای ادامه وارد شوید.",
  "Password changed. Sign in with your new password.":"رمز تغییر کرد. با رمز عبور جدید وارد شوید.",
  "Connect":"اتصال","Verify connection":"بررسی اتصال","Disconnect":"قطع اتصال","Last verified":"آخرین بررسی",
  "connected":"متصل","disconnected":"قطع‌شده","unconfigured":"تنظیم‌نشده","error":"خطا",
  "Date range":"بازه زمانی","Apply":"اعمال","7 days":"۷ روز","14 days":"۱۴ روز","30 days":"۳۰ روز","90 days":"۹۰ روز",
  "New conversations":"گفتگوهای جدید","Conversations with replies":"گفتگوهای پاسخ‌داده‌شده",
  "Median first reply (seconds)":"میانه زمان اولین پاسخ (ثانیه)",
  "Human handoff events":"ارجاع‌ها به کارشناس","Ticket resolution events":"رویدادهای حل تیکت",
  "Daily inbound messages":"پیام‌های ورودی روزانه","Daily activity":"فعالیت روزانه",
  "No inbound messages in this period.":"در این بازه پیام ورودی وجود ندارد.",
  "Date ranges use UTC and include today.":"بازه‌ها بر اساس ساعت جهانی هستند و امروز را در بر می‌گیرند.",
  "Suspended":"تعلیق‌شده",
  "Request failed":"درخواست ناموفق بود",
  "Ask your deployment administrator to configure a dedicated Telegram bot.":"از مدیر سیستم بخواهید یک ربات اختصاصی تلگرام تنظیم کند.",
  "Connecting Telegram requires a public HTTPS address.":"برای اتصال تلگرام، آدرس عمومی HTTPS لازم است.",
  "Disconnect this bot from the workspace inbox?":"اتصال این ربات به Inbox قطع شود؟",
  "Archive this product?":"این محصول آرشیو شود؟",
  "Permanently delete this document?":"این سند برای همیشه حذف شود؟",
  "Remove this team member and clear their assignments?":"این عضو تیم حذف و مسئولیت‌های او آزاد شود؟",
  "Revoke this invitation?":"این دعوت لغو شود؟",
  "Accept the invitation with the email address it was issued to.":"با ایمیلی که دعوت برای آن صادر شده، دعوت را بپذیرید.",
  "Create follow-up tasks when workspace events occur. Disable a rule to stop new runs.":"با رخدادهای فضای کاری، تسک پیگیری خودکار ایجاد کنید. برای توقف اجراهای جدید، قانون را غیرفعال کنید.",
  "Change knowledge publication?":"وضعیت انتشار سند تغییر کند؟",
  "Reprocessing unpublishes this document until it is reviewed again.":"با پردازش مجدد، سند تا زمان بررسی دوباره از انتشار خارج می‌شود.",
  "Apply this change to the run?":"این تغییر در اجرای Workflow اعمال شود؟",
  "customer.created":"ثبت مشتری",
  "lead.created":"ثبت Lead",
  "lead.changed":"تغییر Lead",
  "ticket.created":"ثبت تیکت",
  "ticket.resolved":"حل تیکت",
  "chat.message":"پیام جدید",
  "order.created":"ثبت سفارش",
  "order.fulfilled":"انجام سفارش",
  "Email or password is incorrect":"ایمیل یا رمز عبور اشتباه است.",
  "Sign in to continue":"برای ادامه وارد شوید.",
  "Session expired":"نشست شما منقضی شده است. دوباره وارد شوید.",
  "Workspace not found":"فضای کاری پیدا نشد.",
  "Your role cannot perform this action":"دسترسی لازم برای این عملیات را ندارید.",
  "This email is already registered":"این ایمیل قبلاً ثبت شده است.",
  "A product with this SKU already exists":"محصولی با این SKU قبلاً ثبت شده است.",
  "This workspace already has the same file":"این فایل قبلاً در فضای کاری ثبت شده است.",
  "Only processed documents can be published":"فقط اسناد پردازش‌شده قابل انتشار هستند.",
  "Website chat is unavailable":"چت وب‌سایت در دسترس نیست.",
  "Reopen this conversation before replying":"برای پاسخ، ابتدا مکالمه را باز کنید.",
  "Connect Telegram before sending replies":"قبل از ارسال پاسخ، تلگرام را وصل کنید.",
  "Configure an AI provider before enabling AI drafts":"قبل از فعال‌کردن پاسخ پیشنهادی، سرویس AI را تنظیم کنید.",
  "File exceeds the configured upload limit":"حجم فایل بیشتر از حد مجاز Upload است.",
  "Paste the token received from BotFather to connect your business bot.":"توکن دریافتی از BotFather را برای اتصال ربات کسب‌وکار وارد کنید.",
  "Telegram bot token":"توکن ربات تلگرام","Show token":"نمایش توکن","Hide token":"مخفی‌کردن توکن",
  "Reconnect saved bot":"اتصال دوباره ربات ذخیره‌شده",
  "Ask your deployment administrator to configure Telegram token storage.":"از مدیر سیستم بخواهید ذخیره‌سازی امن توکن تلگرام را تنظیم کند.",
  "Enter a valid Telegram bot token":"توکن معتبر ربات تلگرام را وارد کنید.",
  "This Telegram bot is already connected to another workspace":"این ربات قبلاً به فضای کاری دیگری متصل شده است.",
  "Disconnect the current Telegram bot before connecting another bot":"قبل از اتصال ربات دیگر، اتصال ربات فعلی را قطع کنید.",
  "Telegram could not verify the bot token":"تلگرام نتوانست توکن ربات را تأیید کند. توکن و اتصال اینترنت را بررسی کنید.",
  "Telegram token storage is not configured":"ذخیره‌سازی امن توکن هنوز تنظیم نشده است.",
  "This bot already uses a different webhook. Use a dedicated bot.":"این ربات به سرویس دیگری متصل است. از ربات اختصاصی فروشگاه استفاده کنید.",
  "Disconnect the existing Telegram webhook before polling":"ابتدا Webhook فعلی ربات را قطع کنید.",
  "Telegram did not confirm the webhook change":"تلگرام تغییر اتصال را تأیید نکرد. دوباره تلاش کنید."
};

export const t = (text) => fa[text] || text;
export const num = (value) => new Intl.NumberFormat("fa-IR").format(value);
export const date = (value) => value ? new Intl.DateTimeFormat("fa-IR", {
  dateStyle: "medium", timeStyle: "short"
}).format(new Date(value)) : "—";

document.documentElement.lang = "fa";
document.documentElement.dir = "rtl";
localStorage.removeItem("crm.language");

export function toggleTheme() {
  const value = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  localStorage.setItem("crm.theme", value);
  document.documentElement.dataset.theme = value;
}
document.documentElement.dataset.theme = localStorage.getItem("crm.theme") ||
  (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");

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
    const error = new Error(t(payload.detail || "Request failed"));
    error.status = response.status;
    throw error;
  }
  return response.json();
}
export const value = (data,key) => String(data.get(key) ?? "");
export const values = (data) => Object.fromEntries(data);
