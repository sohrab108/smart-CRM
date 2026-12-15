import {button,card,date,el,form,note,t} from "./ui.js";

export async function integrationsView(ctx) {
  const panel = card();
  ctx.body.append(panel);
  async function refresh() {
    const info = await ctx.api("/integrations/telegram");
    const configured = info.state !== "unconfigured";
    const heading = el("div",{class:"action-row"},el("h2",{},"Telegram"),el("strong",{},t(info.state)));
    panel.replaceChildren(heading);
    if (!configured) panel.append(note("Ask your deployment administrator to configure a dedicated Telegram bot."));
    else if (!info.ready) panel.append(note("Connecting Telegram requires a public HTTPS address."));
    if (info.checked_at) panel.append(el("p",{class:"caption"},t("Last verified")+" · "+date(info.checked_at)));
    if (info.ready) {
      panel.append(form([],info.state === "connected" ? "Verify connection" : "Connect",async () => {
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
