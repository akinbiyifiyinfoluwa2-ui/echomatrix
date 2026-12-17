import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import WebSocket from "ws";

const __dirname=path.dirname(fileURLToPath(import.meta.url));
const PORT=Number(process.env.PORT||3000);
const APP_ID=process.env.DERIV_APP_ID||"34tI4Nmbm6iSs8HORww03";
const DEMO_ONLY=true;
let session=null;
let engine={running:false,status:"DISCONNECTED",lastPair:null,history:[],message:"Connect a Deriv demo token to begin."};
const json=(res,status,data)=>{res.writeHead(status,{"content-type":"application/json","cache-control":"no-store"});res.end(JSON.stringify(data));};
const readBody=req=>new Promise((resolve,reject)=>{let s="";req.on("data",c=>{s+=c;if(s.length>20000)reject(new Error("Request too large"));});req.on("end",()=>{try{resolve(JSON.parse(s||"{}"));}catch{reject(new Error("Invalid JSON"));}});});
const status=()=>({demoOnly:true,liveTradingEnabled:false,connected:!!session?.ws&&session.ws.readyState===WebSocket.OPEN,engine:{...engine,history:engine.history.slice(-30)}});
async function connectDemo(token){
 if(!token||typeof token!=="string")throw Error("Enter a Deriv Personal Access Token.");
 const headers={Authorization:"Bearer "+token,"Deriv-App-ID":APP_ID,"Content-Type":"application/json"};
 const r=await fetch("https://api.derivws.com/trading/v1/options/accounts",{headers});const body=await r.json();
 if(!r.ok)throw Error(body?.message||body?.error?.message||"Could not retrieve Deriv accounts. Check token and trade permission.");
 const accounts=body?.data?.accounts||body?.accounts||body?.data||[];
 if(!Array.isArray(accounts))throw Error("Unexpected Deriv account response.");
 const demo=accounts.find(a=>String(a.account_type||"").toLowerCase()==="demo"||a.is_virtual===true||String(a.account_category||"").toLowerCase()==="demo");
 if(!demo)throw Error("No demo Options account returned. Live accounts are never selected.");
 const id=demo.account_id||demo.id;if(!id)throw Error("Demo account response did not include an account ID.");
 const or=await fetch("https://api.derivws.com/trading/v1/options/accounts/"+encodeURIComponent(id)+"/otp",{method:"POST",headers,body:"{}"});const otp=await or.json();
 if(!or.ok)throw Error(otp?.message||"Could not create demo WebSocket session.");
 const wsUrl=otp?.data?.url||otp?.url;
 if(!wsUrl||!wsUrl.startsWith("wss://api.derivws.com/")||!wsUrl.includes("/ws/demo"))throw Error("Deriv did not return a verified demo WebSocket URL. Connection refused.");
 const ws=new WebSocket(wsUrl);
 await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error("Demo WebSocket connection timed out.")),12000);ws.once("open",()=>{clearTimeout(t);resolve();});ws.once("error",e=>{clearTimeout(t);reject(e);});});
 session={ws,accountId:id,token,pending:new Map(),watch:new Map(),seq:0};
 ws.on("message",raw=>{let m;try{m=JSON.parse(raw.toString());}catch{return;}const cb=m.req_id&&session?.pending.get(m.req_id);if(cb){session.pending.delete(m.req_id);cb(m);}if(m.msg_type==="proposal_open_contract"&&m.proposal_open_contract){const c=m.proposal_open_contract;session.watch.get(String(c.contract_id))?.(c);}});
 ws.on("close",()=>{engine.running=false;engine.status="DISCONNECTED";engine.message="Demo connection closed.";session=null;});
 engine.status="CONNECTED_DEMO";engine.message="Connected to Deriv demo. Live trading is disabled.";
 return {connected:true,account:demo.account_name||"Deriv Demo",mode:"DEMO_ONLY"};
}
function request(data,timeout=10000){if(!session||session.ws.readyState!==WebSocket.OPEN)return Promise.reject(Error("Demo connection is not open."));const req_id=++session.seq;return new Promise((resolve,reject)=>{const t=setTimeout(()=>{session.pending.delete(req_id);reject(Error("Deriv request timed out."));},timeout);session.pending.set(req_id,m=>{clearTimeout(t);m.error?reject(Error(m.error.message||"Deriv request failed.")):resolve(m);});session.ws.send(JSON.stringify({...data,req_id}));});}
async function buyLeg(contract_type,stake,symbol){const q=await request({proposal:1,amount:stake,basis:"stake",contract_type,currency:"USD",duration:2,duration_unit:"t",symbol});const p=q.proposal;if(!p?.id)throw Error(contract_type+" proposal missing.");const b=await request({buy:p.id,price:Number(p.ask_price)});const c=b.buy;if(!c?.contract_id)throw Error(contract_type+" buy failed.");return {contractId:String(c.contract_id),type:contract_type,buyPrice:Number(c.buy_price||p.ask_price),payout:Number(p.payout||0),status:"OPEN",profit:null};}
async function executePair({stake=3,symbol="R_100"}={}){
 if(!session||session.ws.readyState!==WebSocket.OPEN)throw Error("Connect a Deriv demo account first.");
 if(engine.running)throw Error("A pair is already executing.");
 if(!Number.isFinite(stake)||stake<0.35||stake>5)throw Error("Stake must be $0.35–$5 per leg during demo validation.");
 engine.running=true;engine.status="EXECUTING_PAIR";engine.message="Submitting paired Rise and Fall contracts.";
 try{
  const [rise,fall]=await Promise.all([buyLeg("CALL",stake,symbol),buyLeg("PUT",stake,symbol)]);
  const pair={id:Date.now(),symbol,stakePerLeg:stake,combinedCost:rise.buyPrice+fall.buyPrice,startedAt:new Date().toISOString(),rise,fall,status:"OPEN"};
  engine.lastPair=pair;engine.history.push(pair);
  for(const leg of [rise,fall]){session.watch.set(leg.contractId,c=>{leg.status=c.is_sold?"SETTLED":"OPEN";leg.profit=Number(c.profit??0);leg.exitSpot=c.exit_spot??null;pair.status=[rise,fall].every(x=>x.status==="SETTLED")?"SETTLED":"OPEN";if(pair.status==="SETTLED"){pair.combinedProfit=Number(rise.profit)+Number(fall.profit);pair.settledAt=new Date().toISOString();engine.running=false;engine.status="CONNECTED_DEMO";engine.message="Pair settled; combined demo result recorded.";}});session.ws.send(JSON.stringify({proposal_open_contract:1,contract_id:Number(leg.contractId),subscribe:1}));}
  engine.message="Both contracts purchased; waiting for settlement.";return pair;
 }catch(e){engine.running=false;engine.status="CONNECTED_DEMO";engine.message="Pair failed or may be partially executed. No automatic retry.";throw e;}
}
const server=http.createServer(async(req,res)=>{const u=new URL(req.url,"http://localhost");
 if(req.method==="GET"&&u.pathname==="/health")return json(res,200,{ok:true,mode:"DEMO_ONLY",liveTradingEnabled:false});
 if(req.method==="GET"&&u.pathname==="/api/status")return json(res,200,status());
 if(req.method==="POST"&&u.pathname==="/api/connect-demo"){try{return json(res,200,await connectDemo((await readBody(req)).token));}catch(e){return json(res,400,{error:e.message});}}
 if(req.method==="POST"&&u.pathname==="/api/disconnect"){engine.running=false;session?.ws.close();session=null;engine.status="DISCONNECTED";return json(res,200,{ok:true});}
 if(req.method==="POST"&&u.pathname==="/api/execute-pair"){try{return json(res,200,{ok:true,pair:await executePair(await readBody(req))});}catch(e){return json(res,400,{error:e.message});}}
 if(req.method==="POST"&&u.pathname==="/api/stop"){engine.running=false;engine.message="Stopped future pairs; open contracts continue to settlement.";return json(res,200,{ok:true,message:engine.message});}
 if(req.method==="GET"&&u.pathname==="/"){res.writeHead(200,{"content-type":"text/html; charset=utf-8"});return fs.createReadStream(path.join(__dirname,"public","index.html")).pipe(res);}
 return json(res,404,{error:"Not found"});});
server.listen(PORT,"0.0.0.0",()=>console.log("Deriv Pair Engine listening on",PORT));
