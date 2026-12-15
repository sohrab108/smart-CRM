import {button,card,check,date,el,form,input,modal,note,num,select,status,table,t,textArea,value,values} from "./ui.js";

const options = (items) => items.map(item => [item,item]);
const allow = (ctx, roles) => ["owner","admin",...roles].includes(ctx.role);
const actionRow = (...items) => el("div",{class:"controls"},items);
const fileInput = (accept) => input("file","File","",{type:"file",accept,required:true});

async function confirmAction(title,text,handler) {
  const body = form([el("p",{},t(text))],title,async () => {
    await handler();
    dialog.close();
  });
  const dialog = modal(title,body);
}

async function paged(ctx,path,render) {
  let page = 0, search = "", request = 0;
  const list = el("div");
  const paging = el("div",{class:"controls"});
  const filter = form([input("q","Search","",{maxlength:200,type:"search"})],"Search",async data => {
    search = value(data,"q"); page = 0; await refresh();
  });
  async function refresh() {
    const id = ++request;
    paging.querySelectorAll("button").forEach(item => {item.disabled = true;});
    try {
      const rows = await ctx.api(path + "?" + new URLSearchParams({q:search,offset:page * 50}));
      if (id !== request || !ctx.active()) return;
      list.replaceChildren(render(rows,refresh));
      paging.replaceChildren(button("Previous",() => {page--; refresh();},{disabled:page===0}),
        button("Next",() => {page++; refresh();},{disabled:rows.length<50 || page>=200}));
    } catch (error) {
      if (id === request) list.replaceChildren(el("p",{class:"error",role:"alert"},error.message),
        button("Retry",refresh));
    }
  }
  const root = el("div",{class:"stack"},el("div",{class:"toolbar"},filter,paging),list);
  await refresh();
  return {root,refresh};
}

function productEditor(ctx,row,refresh) {
  const fields = [
    input("sku","SKU",row?.sku,{required:true,maxlength:100}),
    input("name","Name",row?.name,{required:true,maxlength:200}),
    input("category","Category",row?.category,{maxlength:100}),
    textArea("description","Description",row?.description,{maxlength:4000}),
    input("price","Price",row?.price,{required:true,inputmode:"decimal",pattern:"[0-9]+([.][0-9]{1,4})?"}),
    input("currency","Currency",row?.currency || "USD",{required:true,maxlength:3,pattern:"[A-Za-z]{3}"}),
    input("stock","Stock",row?.stock ?? 0,{required:true,type:"number",min:0,max:2147483647}),
    check("active","Active",row?.active ?? true)
  ];
  const body = form(fields,"Save",async data => {
    await ctx.api("/products" + (row ? "/" + row.id : ""),{method:row ? "PUT":"POST",
      data:{...values(data),active:data.has("active"),attributes:row?.attributes || {}}});
    dialog.close();
    await refresh();
  });
  const dialog = modal(row ? "Edit" : "Add",body);
}

function productImport(ctx,refresh) {
  let mapping, preview;
  const holder = el("div",{class:"stack"});
  const history = card();
  const upload = form([fileInput(".csv,.xlsx")],"Read columns",async data => {
    const sourceFile = data.get("file");
    const columns = await ctx.api("/imports/columns",{method:"POST",data});
    mapping = el("div",{class:"stack"});
    preview = el("div",{class:"stack"});
    holder.replaceChildren(mapping,preview);
    const labels = {sku:"SKU",name:"Name",price:"Price",currency:"Currency",stock:"Stock",
      category:"Category",description:"Description",active:"Active"};
    const fields = columns.fields.map(field => select(field,labels[field] || field,[
      ["","—"],...options(columns.headers)
    ],columns.headers.find(header => header.toLowerCase() === field) ?? "",
    {required:columns.required.includes(field)}));
    mapping.append(form([el("div",{class:"grid"},fields),check("partial","Allow partial import")],
      "Preview import",async selected => {
        const selectedColumns = Object.fromEntries([...selected].filter(([field,column]) => field !== "partial" && column));
        const request = new FormData();
        request.append("file",sourceFile);
        request.append("mapping_json",JSON.stringify(selectedColumns));
        request.append("allow_partial",String(selected.has("partial")));
        const result = await ctx.api("/imports",{method:"POST",data:request});
        preview.replaceChildren(el("div",{class:"stack"},
          el("p",{role:"status"},num(result.valid_count) + " " + t("valid rows")),
          table(["SKU","Name","Price","Currency","Stock"],result.rows.map(item => [
            item.sku,item.name,item.price,item.currency,num(item.stock)
          ])),
          result.errors.length ? table(["Row","Error"],result.errors.map(error => [num(error.row),error.message])) : null,
          result.confirmable ? form([],"Confirm import",async () => {
            const applied = await ctx.api("/imports/" + result.id + "/confirm",{method:"POST"});
            preview.replaceChildren(el("p",{role:"status"},num(applied.imported) + " " + t("products imported")));
            await Promise.all([refresh(),loadHistory()]);
          }) : null
        ));
        await loadHistory();
      }));
  });
  upload.querySelector("input").addEventListener("change",() => holder.replaceChildren());
  async function loadHistory() {
    try {
      const imports = await ctx.api("/imports");
      history.replaceChildren(el("h2",{},t("Import history")),table(
        ["File","Status","Count","Date"],imports.map(row => [row.filename,t(row.state),num(row.valid_count),date(row.created_at)])));
    } catch (error) {
      history.replaceChildren(el("p",{class:"error",role:"alert"},error.message));
    }
  }
  loadHistory();
  return el("div",{class:"stack"},card(el("h2",{},t("Import products")),upload,holder),history);
}

export async function catalogView(ctx) {
  const editable = allow(ctx,["sales"]);
  const catalog = await paged(ctx,"/products",(rows,refresh) => table(
    ["SKU","Name","Category","Price","Stock","Status",...(editable ? ["Action"] : [])],
    rows.map(row => [row.sku,row.name,row.category,row.price+" "+row.currency,num(row.stock),
      t(row.active ? "Active" : "Off"),...(editable ? [actionRow(
        button("Edit",() => productEditor(ctx,row,refresh)),
        row.active && button("Archive",() => confirmAction("Archive","Archive this product?",async () => {
          await ctx.api("/products/" + row.id,{method:"DELETE"}); await refresh();
        }),{class:"danger"})
      )] : [])])
  ));
  ctx.body.append(card(editable ? button("Add",() => productEditor(ctx,null,catalog.refresh),{class:"primary"}) : null,
    catalog.root));
  if (editable) ctx.body.append(productImport(ctx,catalog.refresh));
}

export async function knowledgeView(ctx) {
  const editable = allow(ctx,[]);
  const state = el("div");
  const actions = el("div",{class:"controls"});
  let page = 0;
  let serial = 0, signature;
  async function refresh() {
    const started = ++serial;
    try {
      const files = await ctx.api("/documents?offset=" + page * 50);
      if (!ctx.active() || started !== serial) return;
      const nextSignature = JSON.stringify([page,files]);
      if (signature === nextSignature) return;
      signature = nextSignature;
      state.replaceChildren(table(["File","Status","Published","Date",...(editable ? ["Action"] : [])],
        files.map(file => [file.filename+" · "+t("Version")+" "+num(file.version),el("div",{},t(file.state),file.error && el("p",{class:"error"},file.error)),
          t(file.published ? "Yes" : "No"),date(file.created_at),...(editable ? [actionRow(
          file.state === "ready" && button(file.published ? "Unpublish" : "Publish",() => confirmAction(
            file.published ? "Unpublish" : "Publish","Change knowledge publication?",async () => {
              await ctx.api("/documents/" + file.id,{method:"PATCH",data:{published:!file.published}});
              await refresh();
            })),
          ["ready","failed"].includes(file.state) && button("Reprocess",() => confirmAction(
            "Reprocess","Reprocessing unpublishes this document until it is reviewed again.",async () => {
              await ctx.api("/documents/" + file.id + "/retry",{method:"POST"}); await refresh();
            })),
          button("Upload new version",() => {
            const dialog = modal("Upload new version",form([fileInput(".pdf,.xlsx,.csv,.txt,.md")],
              "Upload",async data => {
                await ctx.api("/documents/"+file.id+"/versions",{method:"POST",data});
                dialog.close();page=0;await refresh();
              }));
          }),
          button("Delete",() => confirmAction("Delete","Permanently delete this document?",async () => {
            await ctx.api("/documents/" + file.id,{method:"DELETE"}); await refresh();
          }),{class:"danger"})
        )] : [])])));
      actions.replaceChildren(button("Previous",() => {page--;refresh();},{disabled:page===0}),
        button("Next",() => {page++;refresh();},{disabled:files.length<50 || page>=200}));
      return files.some(file => ["pending","processing"].includes(file.state));
    } catch (error) {
      if (started === serial) {
        signature = null;
        state.replaceChildren(el("p",{class:"error",role:"alert"},error.message));
      }
      return false;
    }
  }
  const output = el("div",{class:"stack",role:"status"});
  ctx.body.append(card(el("h2",{},t("Search knowledge")),form(
    [input("q","Search","",{type:"search",required:true,minlength:2,maxlength:400})],"Search",async data => {
      const results = await ctx.api("/knowledge/search?q=" + encodeURIComponent(value(data,"q")));
      output.replaceChildren(...(results.length ? results.map(row => card(
        el("h3",{},row.filename),el("p",{class:"caption"},row.source),el("p",{class:"snippet"},row.body)
      )) : [note("No matching published sources.")]));
    }),output));
  if (editable) ctx.body.append(card(el("h2",{},t("Upload a document")),form([fileInput(".pdf,.xlsx,.csv,.txt,.md")],
    "Upload",async (data,element) => {
      await ctx.api("/documents",{method:"POST",data});
      element.reset();page=0;await refresh();
    })));
  ctx.body.append(card(actions,state));
  await refresh();
  const timer = setInterval(() => {if (!document.hidden && ctx.active()) refresh();},3500);
  return () => clearInterval(timer);
}

const configs = {
  customers:{roles:["sales","support"],list:["Name","Email","Date"],
    columns:row => [row.name,row.email,date(row.created_at)]},
  leads:{roles:["sales"],list:["Title","Stage","Date"],columns:row => [row.title,t(row.stage),date(row.created_at)]},
  tasks:{roles:["sales","support"],list:["Title","Due","Completed"],
    columns:row => [row.title,date(row.due_at),t(row.completed ? "Yes":"No")]},
  tickets:{roles:["support"],list:["Title","Status","Priority"],columns:row => [row.title,t(row.status),t(row.priority)]},
  orders:{roles:["sales"],list:["Reference","Status","Total"],columns:row => [row.reference,t(row.status),row.total+" "+row.currency]}
};

async function timeline(ctx,row,refresh) {
  const body = el("div",{class:"stack"},note("Loading…"));
  const dialog = modal("Timeline",body);
  try {
    const data = await ctx.api("/customers/" + row.id + "/timeline");
    body.replaceChildren(el("h3",{},data.customer.name),el("p",{class:"snippet"},data.customer.notes),
      table(["Action","Reference","Date"],data.events.map(item => [
        t(item.kind[0].toUpperCase()+item.kind.slice(1)),item.label,date(item.created_at)
      ])));
  } catch(error) {
    body.replaceChildren(el("p",{class:"error",role:"alert"},error.message));
  }
}

async function recordEditor(ctx,kind,row,refresh) {
  const loading = el("div",{class:"stack"},note("Loading…"));
  const dialog = modal(row ? "Edit" : "Add",loading);
  try {
    const fields = [];
    if (kind === "customers") fields.push(
      input("name","Name",row?.name,{required:true,maxlength:100}),
      input("email","Email",row?.email,{maxlength:254,type:"email"}),
      textArea("notes","Notes",row?.notes,{maxlength:4000})
    );
    else {
      const customers = [];
      let batch;
      do {
        batch = await ctx.api("/records/customers?offset=" + customers.length);
        customers.push(...batch);
      } while (batch.length === 50 && customers.length <= 10000);
      if (!customers.length) {loading.replaceChildren(note("Create a customer first."));return;}
      const choices = customers.map(customer => [customer.id,customer.name+(customer.email ? " · "+customer.email:"")]);
      fields.push(select("customer_id","Customer",choices,row?.customer_id || choices[0][0],{required:true}));
      if (kind !== "orders") fields.push(input("title","Title",row?.title,{required:true,maxlength:100}));
    }
    if (kind === "leads") fields.push(select("stage","Stage",options(["new","qualified","proposal","won","lost"]),row?.stage || "new"));
    if (kind === "tasks") {
      const members = await ctx.api("/members");
      let localDue = "";
      if (row?.due_at) {
        const parsed = new Date(row.due_at);
        localDue = new Date(parsed.valueOf() - parsed.getTimezoneOffset()*60000).toISOString().slice(0,16);
      }
      fields.push(input("due_at","Due",localDue,{type:"datetime-local"}),
        select("assigned_to","Assignment",[["","Unassigned"],...members.map(user => [user.id,user.name])],row?.assigned_to),
        check("completed","Completed",row?.completed));
    }
    if (kind === "tickets") fields.push(
      select("status","Status",options(["open","in_progress","resolved"]),row?.status || "open"),
      select("priority","Priority",options(["low","normal","high"]),row?.priority || "normal"));
    if (kind === "orders") fields.push(
      input("reference","Reference",row?.reference,{required:true,maxlength:100}),
      input("total","Total",row?.total,{required:true,inputmode:"decimal",pattern:"[0-9]+([.][0-9]{1,4})?"}),
      input("currency","Currency",row?.currency || "USD",{required:true,maxlength:3,pattern:"[A-Za-z]{3}"}),
      select("status","Status",options(["pending","confirmed","fulfilled","canceled"]),row?.status || "pending"));
    loading.replaceChildren(form(fields,"Save",async data => {
      const payload = values(data);
      if (kind === "tasks") {
        payload.due_at = payload.due_at ? new Date(payload.due_at).toISOString() : null;
        payload.assigned_to ||= null;
        payload.completed = data.has("completed");
      }
      await ctx.api("/records/" + kind + (row ? "/" + row.id:""),{method:row ? "PUT":"POST",data:payload});
      dialog.close(); await refresh();
    }));
  } catch(error) {
    loading.replaceChildren(el("p",{class:"error",role:"alert"},error.message));
  }
}

export async function recordsView(ctx,kind) {
  const config = configs[kind];
  const editable = allow(ctx,config.roles);
  const actions = editable || kind === "customers";
  const result = await paged(ctx,"/records/" + kind,(rows,refresh) => table(
    [...config.list,...(actions ? ["Action"] : [])],
    rows.map(row => [...config.columns(row),...(actions ? [actionRow(
      editable && button("Edit",() => recordEditor(ctx,kind,row,refresh)),
      kind === "customers" && button("Timeline",() => timeline(ctx,row,refresh))
    )] : [])])
  ));
  ctx.body.append(card(editable && button("Add",() => recordEditor(ctx,kind,null,result.refresh),{class:"primary"}),result.root));
}
