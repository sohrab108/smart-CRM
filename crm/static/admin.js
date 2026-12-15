import {button,card,check,date,el,form,input,modal,note,select,table,t,value,values} from "./ui.js";

const admin = ctx => ["owner","admin"].includes(ctx.role);
const options = list => list.map(value => [value,value]);
const err = error => el("p",{class:"error",role:"alert"},error.message);

function confirmAction(title, message, handler) {
  const dialog = modal(title,form([el("p",{},t(message))],title,async () => {
    await handler(); dialog.close();
  }));
}

export async function teamView(ctx) {
  const listing = card();
  const invitationList = card();
  const result = el("div",{class:"stack",role:"status"});
  async function refresh() {
    const users = await ctx.api("/members");
    listing.replaceChildren(el("h2",{},t("Team members")),table(["Name","Role",...(admin(ctx) ? ["Action"] : [])],
      users.map(user => [user.name,t(user.role),...(admin(ctx) ? [
        user.role === "owner" || (user.role === "admin" && ctx.role !== "owner") ? "—" :
          button("Remove",() => confirmAction("Remove","Remove this team member and clear their assignments?",async () => {
            await ctx.api("/members/"+user.id,{method:"DELETE"}); await refresh();
          }),{class:"danger"})
      ] : [])])));
    if (!admin(ctx)) return;
    const invitations = await ctx.api("/invites");
    invitationList.replaceChildren(el("h2",{},t("Invitations")),table(["Email","Role","Status","Expires","Action"],
      invitations.map(invite => [invite.email,t(invite.role),t(invite.state),date(invite.expires_at),
        invite.state === "pending" && (invite.role !== "admin" || ctx.role === "owner") ?
          button("Revoke",() => confirmAction("Revoke","Revoke this invitation?",async () => {
            await ctx.api("/invites/"+invite.id,{method:"DELETE"}); await refresh();
          })) : "—"
      ])));
  }
  ctx.body.append(listing);
  if (admin(ctx)) {
    const roles = ctx.role === "owner" ? ["support","sales","admin"] : ["support","sales"];
    ctx.body.append(card(el("h2",{},t("Invite a team member")),form([
      input("email","Email","",{type:"email",required:true,maxlength:254}),
      select("role","Role",options(roles),roles[0])
    ],"Create invitation",async data => {
      const response = await ctx.api("/invites",{method:"POST",data:values(data)});
      result.replaceChildren(note("Share this one-time link privately with the invitee."),
        input("invite_link","Invitation link",response.url,{readonly:true}));
      result.querySelector("input").addEventListener("focus",event => event.target.select());
      await refresh();
    }),result),invitationList);
  }
  await refresh();
}

export function consumeInvitation() {
  const match = location.hash.match(/^#invite=([0-9a-f-]{36})\.([A-Za-z0-9_-]{43})$/i);
  if (match) {
    sessionStorage.setItem("crm.invite",JSON.stringify({workspace:match[1],token:match[2]}));
    history.replaceState(null,"",location.pathname + location.search);
  }
  try {return JSON.parse(sessionStorage.getItem("crm.invite"));} catch {return null;}
}

export function invitationView(invite,account,api,done,logout) {
  const body = form([note("Accept the invitation with the email address it was issued to."),
    el("p",{},account.email)],"Accept invitation",async () => {
    const joined = await api("/api/stores/"+invite.workspace+"/invites/accept",{method:"POST",data:{token:invite.token}});
    localStorage.setItem("crm.workspace",joined.tenant_id);
    await done();
  });
  return el("main",{class:"entry"},card(el("h1",{},t("Workspace invitation")),body,
    el("div",{class:"toolbar"},button("Cancel",done),button("Sign out",logout))));
}

const events = ["customer.created","lead.created","lead.changed","ticket.created","ticket.resolved",
  "chat.message","order.created","order.fulfilled"];

export async function workflowView(ctx) {
  const rulesPanel = card();
  const runsPanel = card();
  const actions = {
    approval:[["approve","Approve"],["cancel","Cancel"]],
    queued:[["cancel","Cancel"]],
    failed:[["retry","Retry"]]
  };
  async function refreshRuns() {
    try {
      const runs = await ctx.api("/workflow-runs");
      const heading = el("div",{class:"action-row"},el("h2",{},t("Run history")),button("Refresh",refreshRuns));
      runsPanel.replaceChildren(heading,table(["Title","Status","Scheduled","Action"],runs.map(run => [
        run.task_title,
        el("div",{},t(run.state),run.error && el("p",{class:"error"},run.error)),
        date(run.scheduled_at),
        el("div",{class:"controls"},(actions[run.state] || []).map(([action,label]) =>
          button(label,() => confirmAction(label,"Apply this change to the run?",async () => {
            await ctx.api("/workflow-runs/"+run.id,{method:"PATCH",data:{action}});
            await refreshRuns();
          }))))
      ])));
    } catch(error) {runsPanel.replaceChildren(err(error),button("Retry",refreshRuns));}
  }
  async function refreshRules() {
    try {
      const rows = await ctx.api("/workflows");
      rulesPanel.replaceChildren(table(["Name","Trigger","Title","Status","Action"],rows.map(row => [
        row.name,t(row.trigger),row.task_title,t(row.enabled ? "On":"Off"),button("Edit",() => edit(row))
      ])));
    } catch(error) {rulesPanel.replaceChildren(err(error),button("Retry",refreshRules));}
  }
  function edit(row) {
    const dialog = modal(row ? "Edit workflow":"Create workflow",form([
      input("name","Name",row?.name,{required:true,maxlength:100}),
      select("trigger","Trigger",options(events),row?.trigger || events[0]),
      input("task_title","Task to create",row?.task_title,{required:true,maxlength:100}),
      input("delay_minutes","Delay in minutes",row?.delay_minutes ?? 0,{type:"number",min:0,max:10080,required:true}),
      check("enabled","Enabled",row?.enabled ?? true),
      check("needs_approval","Require approval",row?.needs_approval)
    ],"Save",async data => {
      const payload = {...values(data),delay_minutes:Number(value(data,"delay_minutes")),
        enabled:data.has("enabled"),needs_approval:data.has("needs_approval")};
      await ctx.api("/workflows" + (row ? "/"+row.id : ""),{method:row ? "PUT":"POST",data:payload});
      dialog.close();await refreshRules();
    }));
  }
  ctx.body.append(card(note("Create follow-up tasks when workspace events occur. Disable a rule to stop new runs."),
    button("Create workflow",() => edit(null),{class:"primary"})),rulesPanel,runsPanel);
  await Promise.all([refreshRules(),refreshRuns()]);
}
