import {api,button,card,check,date,el,form,input,note,select,setLanguage,t,textArea,value} from "./ui.js";

const channelName = channel => channel === 'telegram' ? 'Telegram' : t('Website chat');
const roles = {customer:"Customer",agent:"Agent",note:"Internal note"};
const choices = (items) => items.map(item => [item,item]);
const sentMessage = (data, requestId) => ({body:value(data,"body"),request_id:requestId});
const errorMessage = (error) => el("p",{class:"error",role:"alert"},error.message);

function messageHistory(load) {
  const container = el("div",{class:"messages",role:"region","aria-label":t("Message history")});
  const errors = el("div");
  const bySequence = new Map();
  let oldest, canLoad = false;
  const older = button("Load older messages",async () => {
    older.disabled = true;
    try {
      errors.replaceChildren();
      const entries = (await load(oldest)).messages;
      canLoad = entries.length === 100;
      merge(entries,false);
    } catch(error) {
      errors.replaceChildren(errorMessage(error));
    } finally { older.disabled = false; }
  },{hidden:true});
  const content = el("div",{class:"stack"},older,errors,container);
  function merge(rows,scroll=true) {
    let changed = false;
    for (const row of rows) {
      if (bySequence.get(row.sequence)?.delivery_state !== row.delivery_state) {bySequence.set(row.sequence,row);changed=true;}
    }
    if (oldest === undefined && rows.length) canLoad = rows.length === 100;
    const items = [...bySequence.values()].sort((a,b) => a.sequence - b.sequence);
    oldest = items[0]?.sequence;
    older.hidden = !canLoad;
    if (!changed && container.childNodes.length) return;
    const atBottom = container.scrollHeight - container.clientHeight - container.scrollTop < 40;
    const visualOffset = container.scrollHeight - container.scrollTop;
    container.replaceChildren(...(items.length ? items.map(row => el("article",{class:"bubble","data-sender":row.sender},
            el("p",{class:"caption"},t(roles[row.sender])+" · "+date(row.created_at)),el("p",{dir:"auto"},row.body),
      row.delivery_state !== "local" && el("p",{class:"caption"},t(row.delivery_state))
    )) : [note("No messages yet.")]));
    if (scroll && atBottom) container.scrollTop = container.scrollHeight;
    else if (!scroll) container.scrollTop = container.scrollHeight - visualOffset;
  }
  return {content,merge};
}

function messageForm(label,send,internal=false) {
  let attempt;
  const fields = [textArea("body","Message","",{required:true,maxlength:4000}),internal && check("internal","Internal note")];
  return form(fields,label,async (data,element) => {
    const key = JSON.stringify([value(data,"body"),data.has("internal")]);
    if (attempt?.key !== key) attempt = {id:crypto.randomUUID(),key};
    await send(sentMessage(data,attempt.id),data.has("internal"));
    attempt = null;
    element.reset();
  });
}

export async function inboxView(ctx) {
  let selected, refreshDetail, listSequence = 0, detailSequence = 0, listSignature, page = 0;
  let find = {q:"",status:""};
  const entries = el("div");
  const paginator = el("div",{class:"controls"});
  const detail = card(note("Select a conversation"));
  const search = form([input("q","Search","",{type:"search",maxlength:200}),
    select("status","Status",[["","All statuses"],...choices(["open","waiting","closed"])],"")],
    "Search",async data => {
      find = {q:value(data,"q"),status:value(data,"status")};page=0;await refreshList(true);
    });
  ctx.body.append(el("div",{class:"split"},card(search,paginator,entries),detail));

  async function refreshList(force=false) {
    const id = ++listSequence;
    try {
      const rows = await ctx.api("/conversations?" + new URLSearchParams({...find,offset:page*50}));
      if (id !== listSequence || !ctx.active()) return;
      const signature = JSON.stringify([selected,page,rows]);
      if (!force && listSignature === signature) return;
      listSignature = signature;
      entries.replaceChildren(...(rows.length ? rows.map(row => {
        const item = button(row.customer,() => selectConversation(row.id),
          {class:"record","aria-pressed":String(row.id === selected)});
        item.append(el("span",{class:"caption"},channelName(row.channel)+" · "+t(row.status)),
          el("span",{class:"caption"},row.latest?.slice(0,100) || ""));
        return item;
      }) : [note("No records found.")]));
      paginator.replaceChildren(button("Previous",() => {page--;refreshList(true);},{disabled:page===0}),
        button("Next",() => {page++;refreshList(true);},{disabled:rows.length<50 || page>=200}));
    } catch(error) {
      if (id === listSequence && ctx.active()) {
        listSignature = null;
        entries.replaceChildren(errorMessage(error));
      }
    }
  }

  async function selectConversation(id) {
    const generation = ++detailSequence;
    selected = id;
    refreshDetail = null;
    refreshList(true);
    detail.replaceChildren(note("Loading…"));
    const path = "/conversations/" + id;
    const history = messageHistory(before => ctx.api(path + "?before=" + before));
    const draftPanel = el("div",{class:"stack"});
    const errors = el("div");
    try {
      const [current,members,store] = await Promise.all([ctx.api(path),ctx.api("/members"),ctx.api("")]);
      if (generation !== detailSequence || !ctx.active()) return;
      const reply = messageForm("Reply",async (payload,internal) => {
        await ctx.api(path + "/messages",{method:"POST",data:{...payload,internal}});
        await refreshDetail?.();
        await refreshList();
      },true);
      let lastDraftId;
      function showDraft(row) {
        if (!row || row.id === lastDraftId) return;
        lastDraftId = row.id;
        draftPanel.replaceChildren(card(el("h3",{},t("AI draft")),
          note("Review the draft and its sources before sending."),
          el("p",{class:"snippet",dir:"auto"},row.body),
          row.handoff ? note("Human help recommended.") : null,
          row.citations?.length ? el("ul",{},row.citations.map(citation => el("li",{},citation.name+" · "+citation.source))) : null,
          button("Use draft",() => {
            reply.elements.body.value = row.body;
            reply.elements.internal.checked = false;
            reply.elements.body.focus();
          })));
      }
      const workflow = form([
        select("status","Status",choices(["open","waiting","closed"]),current.status),
        select("assigned_to","Assignment",[["","Unassigned"],...members.map(member => [member.id,member.name])],current.assigned_to),
        check("ai_paused","Pause AI (human handoff)",current.ai_paused)
      ],"Save",async (data,element) => {
        const result = await ctx.api(path,{method:"PATCH",data:{
          status:value(data,"status"),assigned_to:value(data,"assigned_to") || null,ai_paused:data.has("ai_paused")
        }});
        savedState = stateSignature(result);
        element.querySelector("[role=status]").hidden = false;
        element.querySelector("[role=status]").textContent = t("Saved.");
        await refreshList();
      });
      const stateSignature = (row) => JSON.stringify([row.status,row.assigned_to,row.ai_paused]);
      let savedState = stateSignature(current);
      const draftRequest = store.ai_enabled && store.ai_configured ?
        form([],"Generate draft",async () => {showDraft(await ctx.api(path+"/drafts",{method:"POST"}));}) : null;
      detail.replaceChildren(el("div",{class:"stack"},el("div",{class:"action-row"},
        el("h2",{},current.customer.name),el("span",{class:"caption"},channelName(current.channel))),
        errors,history.content,reply,card(workflow),draftRequest,draftPanel));
      // Filter optional nodes when inserting directly via DOM methods.
      history.merge(current.messages);
      showDraft(current.draft);
      let update = 0;
      refreshDetail = async () => {
        const serial = ++update;
        try {
          const next = await ctx.api(path);
          if (generation !== detailSequence || serial !== update || !ctx.active()) return;
          errors.replaceChildren();
          history.merge(next.messages);
          showDraft(next.draft);
          const edited = stateSignature({
            status:workflow.elements.status.value,assigned_to:workflow.elements.assigned_to.value || null,
            ai_paused:workflow.elements.ai_paused.checked
          });
          if (edited === savedState && !workflow.contains(document.activeElement)) {
            workflow.elements.status.value = next.status;
            workflow.elements.assigned_to.value = next.assigned_to || "";
            workflow.elements.ai_paused.checked = next.ai_paused;
            savedState = stateSignature(next);
          }
        } catch(error) {
          if (generation === detailSequence && serial === update && ctx.active()) errors.replaceChildren(errorMessage(error));
        }
      };
    } catch(error) {
      if (generation === detailSequence && ctx.active()) detail.replaceChildren(errorMessage(error));
    }
  }

  await refreshList();
  const timer = setInterval(() => {
    if (ctx.active() && !document.hidden) {refreshList();refreshDetail?.();}
  },2500);
  return () => {++detailSequence;clearInterval(timer);};
}

export async function publicView(workspace,replace,brand,appearance) {
  const base = "/api/stores/" + workspace + "/chat";
  const saveKey = "crm.visitor." + workspace;
  let stored;
  try {stored = JSON.parse(sessionStorage.getItem(saveKey));} catch {stored = null;}
  if (!stored?.token) {
    stored = {token:Array.from(crypto.getRandomValues(new Uint8Array(32)),byte => byte.toString(16).padStart(2,"0")).join("")};
    sessionStorage.setItem(saveKey,JSON.stringify(stored));
  }
  const headers = {Authorization:"Bearer " + stored.token};
  let timer, merchant;
  function show() {
    clearInterval(timer);
    const body = el("section",{class:"card stack"});
    replace(el("main",{class:"chat-page stack"},el("header",{class:"action-row"},brand(),appearance(show)),
      el("h1",{},merchant.name),body));
    if (!stored.id) {
      body.append(el("h2",{},t("Contact store support")),form([
        input("name","Your name","",{required:true,maxlength:100,autocomplete:"name"})
      ],"Start chat",async data => {
        const response = await api(base + "/conversations",{method:"POST",headers,data:{name:value(data,"name")}});
        stored.id = response.id;
        sessionStorage.setItem(saveKey,JSON.stringify(stored));
        show();
      }));
      return;
    }
    const path = base + "/conversations/" + stored.id;
    const inbox = messageHistory(before => api(path + "?before=" + before,{headers}));
    const errors = el("div");
    let loading = false;
    async function refresh() {
      if (loading) return;
      loading = true;
      try {
        const data = await api(path,{headers});
        errors.replaceChildren();
        inbox.merge(data.messages);
      } catch(error) {
        errors.replaceChildren(errorMessage(error));
      } finally {loading = false;}
    }
    body.append(inbox.content,errors,messageForm("Send",async data => {
      await api(path+"/messages",{method:"POST",headers,data});
      await refresh();
    }));
    refresh();
    timer = setInterval(() => {if (!document.hidden) refresh();},2500);
  }
  try {
    merchant = await api(base + "/info");
    if (!sessionStorage.getItem("crm.chatLanguage." + workspace)) {
      setLanguage(merchant.locale);
      sessionStorage.setItem("crm.chatLanguage." + workspace,"1");
    }
    show();
  } catch(error) {
    replace(el("main",{class:"chat-page"},brand(),card(errorMessage(error))));
  }
}
