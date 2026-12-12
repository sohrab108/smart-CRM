import {$, api, button, card, check, date, el, form, input, language, modal, note, num,
  select, setLanguage, table, t, toggleTheme, value} from "./ui.js";
import {catalogView, knowledgeView, recordsView} from "./data-views.js";
import {inboxView, publicView} from "./chat.js";
import {consumeInvitation, invitationView, teamView, workflowView} from "./admin.js";
import {accountLink, accountScreen} from './account.js';
import {integrationsView} from './integrations.js';
import {analyticsView} from './analytics.js';

const root = $("app");
const views = {
  overview:"Overview", inbox:"Inbox", customers:"Customers", leads:"Leads", tasks:"Tasks",
  tickets:"Tickets", orders:"Orders", products:"Products", knowledge:"Knowledge base",
  analytics:"Analytics", workflows:"Automations", integrations:"Integrations", team:"Team", audit:"Audit log", settings:"Settings"
};
const metricNames = {
  customers:"Customers", open_conversations:"Open conversations", open_leads:"Open leads",
  open_tickets:"Open tickets", open_tasks:"Open tasks", active_products:"Active products",
  inbound_messages:"Inbound messages", agent_replies:"Agent replies", ai_drafts:"AI drafts", ai_tokens:"AI tokens"
};
let me, active, section = "overview", stopView, loadId = 0;
let mailAvailable = false;

function account(purpose,link=null) {
  accountScreen({purpose,link,api,replace,brand,back:() => credentials()});
}

function brand() {
  return el("div",{class:"brand"},el("span",{class:"logo","aria-hidden":"true"},"S"),"Smart CRM");
}

function replace(content) {
  root.replaceChildren(content);
  root.setAttribute("aria-busy","false");
}

function appearance(refresh) {
  return el("div",{class:"controls"},
    button(language === "en" ? "فارسی" : "English", () => {setLanguage(language === "en" ? "fa" : "en"); refresh();}),
    button("Toggle theme",toggleTheme));
}

function credentials(registering=false) {
  const title = registering ? "Create account" : "Sign in";
  const failure = el("p",{class:"error",role:"alert"});
  const fields = [
    registering && input("name","Name","",{required:true,maxlength:100,autocomplete:"name"}),
    input("email","Email","",{required:true,type:"email",maxlength:254,autocomplete:"email"}),
    input("password","Password","",{required:true,type:"password",minlength:registering ? 12 : 1,
      maxlength:128,autocomplete:registering ? "new-password" : "current-password"})
  ].filter(Boolean);
  replace(el("main",{class:"entry"},brand(),el("div",{class:"entry-split"},
    el("section",{class:"card welcome"},el("h1",{},t("Run your store from one workspace")),
      el("p",{},t("Manage conversations, customer relationships, products, and store knowledge in Smart CRM."))),
    card(el("div",{class:"action-row"},el("h2",{},t(title)),appearance(() => credentials(registering))),
      form(fields,title,async data => {
        const result = await api(registering ? "/api/register" : "/api/login", {method:"POST",data:Object.fromEntries(data)});
        if (result.verification_required) {
          replace(el("main",{class:"entry"},brand(),card(el("h1",{},t("Verify your email")),
            note("Check your email for a verification link."),
            button("Sign in",() => credentials()))));
          return;
        }
        await boot();
      }),el("div",{class:"toolbar"},button(registering ? "Sign in" : "Create account",() => credentials(!registering)),
        !registering && mailAvailable && button("Reset password",() => account("reset")),
        !registering && mailAvailable && button("Resend verification",() => account("verify"))),failure))));
}

function createWorkspace(onboarding=false) {
  let dialog;
  const body = form([
    input("name","Workspace name","",{required:true,maxlength:100}),
    select("locale","Language",[["en","English"],["fa","فارسی"]],language)
  ],"Create workspace",async data => {
    const store = await api("/api/stores",{method:"POST",data:Object.fromEntries(data)});
    localStorage.setItem("crm.workspace",store.tenant_id);
    section = "overview";
    dialog?.close();
    await boot();
  });
  if (onboarding) {
    replace(el("main",{class:"entry"},brand(),card(el("h1",{},t("No workspaces yet")),body,
      el("div",{class:"toolbar"},appearance(() => createWorkspace(true)),button("Sign out",logout)))));
  } else dialog = modal("Create workspace",body);
}

async function logout() {
  try {
    await api("/api/logout",{method:"POST"});
    stopView?.();
    ++loadId;
    localStorage.removeItem("crm.workspace");
    credentials();
  } catch (error) {
    const message = $("shell-error");
    if (message) { message.hidden = false; message.textContent = error.message; }
    else modal("Sign out",el("p",{class:"error",role:"alert"},error.message));
  }
}

function shell() {
  const navigation = el("nav",{"aria-label":t("Workspace")});
  const paths = Object.entries(views).filter(([key]) => !["audit","workflows","integrations"].includes(key) || ["owner","admin"].includes(active.role));
  for (const [key,label] of paths) {
    navigation.append(button(label,() => show(key),{"data-view":key}));
  }
  const chooser = select("workspace","Workspace",me.stores.map(store => [
    store.tenant_id, store.suspended ? store.name + " (" + t("Suspended") + ")" : store.name
  ]),active.tenant_id);
  chooser.querySelector("select").addEventListener("change",event => {
    active = me.stores.find(store => store.tenant_id === event.target.value);
    localStorage.setItem("crm.workspace",active.tenant_id);
    section = "overview";
    shell();
  });
  const side = el("aside",{class:"sidebar"},brand(),chooser,navigation);
  const top = el("header",{class:"topbar"},el("strong",{},active.name),
    el("div",{class:"controls"},appearance(shell),button("Create workspace",() => createWorkspace()),button("Sign out",logout)));
  const content = el("main",{id:"content",class:"content"});
  replace(el("div",{class:"shell"},side,el("div",{class:"workspace"},top,
    el("p",{id:"shell-error",class:"status error",role:"alert",hidden:true}),content)));
  show(section);
}

async function overview(ctx) {
  const data = await ctx.api("/dashboard");
  ctx.body.append(note("Overview of your workspace activity."),el("div",{class:"grid metrics"},Object.entries(data.metrics).map(
    ([key,count]) => el("section",{class:"card metric"},el("p",{class:"muted"},t(metricNames[key] || key)),el("strong",{},num(count)))
  )),el("div",{class:"grid"},
    card(el("h2",{},t("Sales pipeline")),table(["Stage","Count"],data.pipeline.map(row => [t(row.stage),num(row.count)]))),
    card(el("h2",{},t("Orders by currency")),table(["Currency","Orders","Total"],data.order_totals.map(
      row => [row.currency,num(row.orders),row.total]
    )))
  ));
}

async function settingsView(ctx) {
  const store = await ctx.api("");
  const admin = ["owner","admin"].includes(active.role);
  const chatUrl = new URL("/chat/" + active.tenant_id,location.origin);
  const fields = [
    input("name","Workspace name",store.name,{required:true,maxlength:100,disabled:!admin}),
    select("locale","Language",[["en","English"],["fa","فارسی"]],store.locale,{disabled:!admin}),
    check("chat_enabled","Enable website chat",store.chat_enabled,{disabled:!admin}),
    check("ai_enabled","Enable AI drafts",store.ai_enabled,{disabled:!admin || !store.ai_configured})
  ];
  const saved = el("p",{class:"status",role:"status"});
  const statusCard = card(el("h2",{},t("Website chat")),
    store.chat_enabled ? el("a",{href:chatUrl.pathname,target:"_blank",rel:"noopener"},chatUrl.href) : note("Off"));
  ctx.body.append(el("div",{class:"split"},card(
    admin ? form(fields,"Save",async data => {
      const updated = await ctx.api("",{method:"PUT",data:{name:value(data,"name"),locale:value(data,"locale"),
        chat_enabled:data.has("chat_enabled"),ai_enabled:data.has("ai_enabled")}});
      Object.assign(active,updated);
      shell();
    }) : el("div",{class:"form"},fields),
    !store.ai_configured && note("AI provider configuration is required."),saved
  ),statusCard));
}

async function audit(ctx) {
  const rows = await ctx.api("/audit");
  ctx.body.append(card(table(["Action","Reference","Date"],rows.map(row => [
    row.action,row.resource_id || "—",date(row.created_at)
  ]))));
}

async function show(key) {
  stopView?.();
  stopView = null;
  section = key;
  const currentLoad = ++loadId;
  const workspace = active.tenant_id;
  const role = active.role;
  const parent = $("content");
  for (const item of root.querySelectorAll("[data-view]")) {
    if (item.dataset.view === key) item.setAttribute("aria-current","page");
    else item.removeAttribute("aria-current");
  }
  const body = el("div",{class:"stack","aria-busy":"true"},el("p",{role:"status"},t("Loading…")));
  parent.replaceChildren(el("h1",{},t(views[key])),body);
  const view = {overview,analytics:analyticsView,inbox:inboxView,products:catalogView,knowledge:knowledgeView,
    team:teamView,workflows:workflowView,integrations:integrationsView,audit,settings:settingsView}[key] || (ctx => recordsView(ctx,key));
  const content = el("div",{class:"stack"});
  const context = {body:content,role,workspace,active:() => currentLoad === loadId,
    api:(path,options) => api("/api/stores/" + workspace + path,options),reload:() => show(key)};
  try {
    const cleanup = await view(context);
    if (currentLoad !== loadId) { cleanup?.(); return; }
    stopView = cleanup;
    body.replaceWith(content);
  } catch (error) {
    if (currentLoad === loadId) body.replaceWith(card(el("p",{class:"error",role:"alert"},error.message),
      button("Retry",() => show(key))));
  }
}

async function boot() {
  const chatRoute = location.pathname.match(/^\/chat\/([0-9a-f-]{36})\/?$/i);
  if (chatRoute) {
    await publicView(chatRoute[1],replace,brand,appearance);
    return;
  }
  try {
    const invite = consumeInvitation();
    me = await api("/api/me");
    if (invite) {
      replace(invitationView(invite,me.user,api,async () => {
        sessionStorage.removeItem("crm.invite");
        await boot();
      },logout));
      return;
    }
    if (!me.stores.length) { createWorkspace(true); return; }
    active = me.stores.find(store => store.tenant_id === localStorage.getItem("crm.workspace")) || me.stores[0];
    localStorage.setItem("crm.workspace",active.tenant_id);
    shell();
  } catch (error) {
    if (error.status === 401) {
      const capability = await api("/api/account/capabilities").catch(() => ({}));
      mailAvailable = Boolean(capability.email);
      credentials();
    }
    else replace(el("main",{class:"entry"},brand(),card(el("p",{class:"error",role:"alert"},error.message),button("Retry",boot))));
  }
}
const redemption = accountLink();
if (redemption) {
  mailAvailable = true;
  account(redemption.purpose,redemption);
} else boot();
