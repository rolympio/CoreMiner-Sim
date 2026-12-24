// Cliente OPC UA independente (node-opcua, MIT): valida o servidor do CoreMiner sem asyncua.
// Uso: node ua_node_client.mjs opc.tcp://127.0.0.1:4845/CoreMiner/VirtualPlant
import { OPCUAClient, AttributeIds, DataType, StatusCodes, MessageSecurityMode, SecurityPolicy,
         TimestampsToReturn, ClientSubscription, ClientMonitoredItem } from "node-opcua-client";

const url = process.argv[2];
const SP = "Feed.misturador.first.Solids.SP";
const ACT = "Feed.misturador.first.Solids.ACT";
const PV = "Stream.ciclone.overflow.solids_tph.PV";
const client = OPCUAClient.create({ endpointMustExist: false,
  securityMode: MessageSecurityMode.None, securityPolicy: SecurityPolicy.None });
const results = [];
const check = (name, ok, detail) => { results.push({ name, ok, detail }); console.log(ok ? "PASS" : "FAIL", name, detail ?? ""); };
await client.connect(url);
const session = await client.createSession();
const ns = (await session.readNamespaceArray()).indexOf("urn:coreminer:virtual-plant:1");
check("namespace registrado", ns > 0, `ns=${ns}`);
const id = (tag) => `ns=${ns};s=${tag}`;
const read = async (tag) => session.read({ nodeId: id(tag), attributeId: AttributeIds.Value }, 0);
const dv = await read(SP);
check("leitura SP Good com SourceTimestamp", dv.statusCode === StatusCodes.Good && !!dv.sourceTimestamp, `${dv.value.value}`);
const browse = await session.browse("ns=0;i=85");
check("browse raiz Objects contém CoreMiner", browse.references.some(r => r.browseName.name === "CoreMiner"));
const write = async (tag, value, type = DataType.Double) =>
  session.write({ nodeId: id(tag), attributeId: AttributeIds.Value, value: { value: { dataType: type, value } } });
check("escrita legal Good", (await write(SP, 130)) === StatusCodes.Good);
check("releitura = 130", (await read(SP)).value.value === 130);
check("fora de faixa -> BadOutOfRange", (await write(SP, 9999)) === StatusCodes.BadOutOfRange);
check("NaN -> BadOutOfRange", (await write(SP, NaN)) === StatusCodes.BadOutOfRange);
check("tipo errado -> BadTypeMismatch", (await write(SP, "x", DataType.String)) === StatusCodes.BadTypeMismatch);
check("somente leitura -> BadNotWritable", (await write(PV, 1)) === StatusCodes.BadNotWritable);
check("valor preservado após recusas", (await read(SP)).value.value === 130);
const seen = [];
const sub = ClientSubscription.create(session, { requestedPublishingInterval: 100, requestedLifetimeCount: 60,
  requestedMaxKeepAliveCount: 10, maxNotificationsPerPublish: 100, publishingEnabled: true, priority: 1 });
const item = ClientMonitoredItem.create(sub, { nodeId: id(ACT), attributeId: AttributeIds.Value },
  { samplingInterval: 50, discardOldest: true, queueSize: 10 }, TimestampsToReturn.Both);
item.on("changed", (v) => seen.push(v.value.value));
await new Promise(r => setTimeout(r, 4000));
check("subscription recebe variação de ACT após SP 130", seen.length >= 2 && seen[seen.length - 1] > seen[0], JSON.stringify(seen.slice(0, 3)) + "...");
await sub.terminate(); await session.close(); await client.disconnect();
const failed = results.filter(r => !r.ok).length;
console.log(`RESUMO ${results.length - failed}/${results.length} aprovados`);
process.exit(failed ? 1 : 0);
