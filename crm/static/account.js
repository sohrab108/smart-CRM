import {button,card,el,form,input,t,value} from "./ui.js";

export function accountLink() {
  const match = location.hash.match(/^#account=(verify|reset)\.([0-9a-f-]{36})\.([0-9a-f]{64})$/);
  if (!match) return null;
  history.replaceState(null,"",location.pathname + location.search);
  return {purpose:match[1],account_link:match[2],signature:match[3]};
}

export function accountScreen({purpose,link,api,replace,brand,back}) {
  const verifying = purpose === "verify";
  const title = link ? (verifying ? "Verify your email" : "Set a new password") :
    (verifying ? "Resend verification" : "Reset password");
  const body = el("div",{class:"stack"});
  const fields = link ? [input("password",verifying ? "Password" : "New password","",{
    type:"password",required:true,minlength:12,maxlength:128,
    autocomplete:verifying ? "current-password":"new-password"
  })] : [input("email","Email","",{type:"email",required:true,maxlength:254})];
  body.append(form(fields,link ? (verifying ? "Verify":"Save"):"Request link",async data => {
    if (link) await api("/api/account/redeem",{method:"POST",data:{...link,password:value(data,"password")}});
    else await api("/api/account/links",{method:"POST",data:{purpose,email:value(data,"email")}});
    const message = link ? (verifying ? "Email verified. Sign in to continue." :
      "Password changed. Sign in with your new password.") :
      "If this address is eligible, Smart CRM will send a link.";
    body.replaceChildren(el("p",{role:"status"},t(message)));
  }));
  replace(el("main",{class:"entry"},brand(),card(el("h1",{},t(title)),body,button("Sign in",back))));
}
