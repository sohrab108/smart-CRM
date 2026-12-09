import {card,el,form,note,num,select,table,t} from "./ui.js";

export async function analyticsView(ctx) {
  const content = el("div",{class:"stack"});
  const controls = form([select("days","Date range",[[7,"7 days"],[14,"14 days"],[30,"30 days"],[90,"90 days"]],14)],
    "Apply",async data => show(data.get("days")));
  function metric(label,number) {
    return el("section",{class:"card metric"},el("p",{class:"muted"},t(label)),
      el("strong",{},number === null ? "—" : num(number)));
  }
  async function show(days) {
    const {series,service,events} = await ctx.api("/analytics?days="+days);
    const peak = Math.max(1,...series.map(row => row.received));
    const graph = series.some(row => row.received) ?
      el("div",{class:"traffic-list"},series.map(row => el("div",{class:"traffic-row"},
        el("time",{datetime:row.day,dir:"ltr"},row.day),
        el("meter",{min:0,max:peak,value:row.received,"aria-label":t("Inbound messages")+" "+row.day}),
        el("strong",{},num(row.received))))) : note("No inbound messages in this period.");
    content.replaceChildren(el("div",{class:"grid"},
      metric("New conversations",service.started),metric("Conversations with replies",service.responded),
      metric("Median first reply (seconds)",service.median_seconds),
      metric("Human handoff events",events.handoffs),metric("Ticket resolution events",events.tickets_resolved)
    ),card(el("h2",{},t("Daily inbound messages")),graph),
    card(el("h2",{},t("Daily activity")),table(["Date","Inbound messages","Agent replies","AI drafts","AI tokens"],
      series.map(row => [el("time",{datetime:row.day,dir:"ltr"},row.day),num(row.received),
        num(row.replies),num(row.drafts),num(row.tokens)]))));
  }
  ctx.body.append(card(note("Date ranges use UTC and include today."),controls),content);
  await show(14);
}
