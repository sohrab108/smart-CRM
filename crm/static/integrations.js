import {button,card,date,el,form,input,note,t,value} from "./ui.js";

export async function integrationsView(ctx) {
  const panel = card();
  ctx.body.append(panel);
  async function refresh() {
    const info = await ctx.api("/integrations/telegram");
    const configured = info.state !== "unconfigured";
    const heading = el("div",{class:"action-row"},el("h2",{},"Telegram"),el("strong",{},t(info.state)));
    panel.replaceChildren(heading);
    if (info.username) panel.append(el("p",{class:"caption",dir:"ltr"},"@"+info.username));
    if (info.can_configure) {
      panel.append(note("Paste the token received from BotFather to connect your business bot."));
      const field = input("token","Telegram bot token","",{type:"password",required:true,maxlength:128,autocomplete:"off",spellcheck:"false",dir:"ltr"});
      const control = field.querySelector("input");
      const toggle = button("",() => {
        const hidden = control.type === "password";
        control.type = hidden ? "text" : "password";
        toggle.setAttribute("aria-label",t(hidden ? "Hide token" : "Show token"));
        toggle.setAttribute("aria-pressed",String(hidden));
      },{class:"token-eye","aria-label":t("Show token"),"aria-pressed":"false"});
      toggle.append(el("span",{class:"eye-icon","aria-hidden":"true"}));
      field.append(el("span",{class:"token-control"},control,toggle));
      panel.append(form([field],"Connect",async data => {
        await ctx.api("/integrations/telegram/connect",{method:"POST",data:{token:value(data,"token")}});
        control.value = "";
        await refresh();
      }));
    } else if (!info.ready) panel.append(note("Ask your deployment administrator to configure Telegram token storage."));
    if (info.checked_at) panel.append(el("p",{class:"caption"},t("Last verified")+" · "+date(info.checked_at)));
    if (info.ready) {
      panel.append(form([],info.state === "connected" ? "Verify connection" : "Reconnect saved bot",async () => {
        await ctx.api("/integrations/telegram/connect",{method:"POST"});
        await refresh();
      }));
      if (info.state === "connected" || info.state === "error") {
        panel.append(button("Disconnect",() => {
          const confirm = form([note("Disconnect this bot from the workspace inbox?")],"Disconnect",async () => {
            await ctx.api("/integrations/telegram/disconnect",{method:"POST"});
            dialog.close(); await refresh();
          });
          const dialog = el("dialog",{},confirm,button("Cancel",() => dialog.close()));
          document.body.append(dialog);
          dialog.addEventListener("close",() => dialog.remove(),{once:true});
          dialog.showModal();
        }));
      }
    }
  }
  await refresh();
}
