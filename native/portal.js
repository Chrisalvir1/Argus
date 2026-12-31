const $ = id => document.getElementById(id);
const controls = document.querySelectorAll('input,button');
let revision;
async function post(path, body) {
  const r = await fetch(path, {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if (!r.ok) throw Error();
  return r.json();
}
$('name').oninput = () => {
  revision = undefined;
  $('state').textContent = '';
  $('commands').hidden = true;
};
for (const button of document.querySelectorAll('button')) {
  button.onclick = async () => {
    const action = button.dataset.action;
    const enroll = action === 'register';
    controls.forEach(el => el.disabled = true);
    $('commands').hidden = true;
    $('state').textContent = 'Confirma con tu passkey · ' + button.textContent;
    try {
      const request = {action,revision,name:$('name').value.trim()};
      if (enroll) request.invite = $('invite').value;
      $('invite').value = '';
      const {ticket,options} = await post('/begin',request);
      const credential = enroll
        ? await navigator.credentials.create({publicKey: PublicKeyCredential.parseCreationOptionsFromJSON(options)})
        : await navigator.credentials.get({publicKey: PublicKeyCredential.parseRequestOptionsFromJSON(options)});
      const result = await post('/finish',{ticket,credential:credential.toJSON()});
      if (result.registered) {
        $('state').textContent = 'Passkey registrada. Consulta el estado para continuar.';
        return;
      }
      revision = result.revision;
      const modes = ['Desarmado','En casa','Ausente','Noche'];
      $('state').textContent = [
        result.triggered ? 'ALARMA DISPARADA' : modes[result.mode],
        result.sos ? 'SOS activo' : 'SOS inactivo',
        result.waiting ? 'Armado pendiente · '+modes[result.waiting] : '',
        !result.connected ? 'Sensor sin conexión' : result.open ? 'Contacto abierto o sin verificar' : 'Contacto cerrado',
        'Revisión '+revision
      ].filter(Boolean).join('\n');
      $('commands').hidden = false;
    } catch {
      revision = undefined;
      $('state').textContent = 'Sin confirmación. Consulta el estado antes de repetir la acción.';
    } finally { controls.forEach(el => el.disabled = false); }
  };
}
