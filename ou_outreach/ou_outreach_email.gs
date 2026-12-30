/**
 * Envía el correo de revitalización a cada unidad (rama, capítulo o grupo de
 * afinidad) de la pestaña "Outreach".
 *
 * Pasos:
 *   1. Cree una hoja en Google Sheets. En Archivo > Importar, suba
 *      ou_outreach.csv, elija "Insertar hojas nuevas" y llame a esa pestaña
 *      "Outreach". Si no quiere escribirle a alguna unidad, borre su fila.
 *   2. En la hoja, abra Extensiones > Apps Script, borre lo que aparezca,
 *      pegue todo este archivo y guarde.
 *   3. Abajo, en RESPONSE_DEADLINE_TEXT, escriba la fecha límite de respuesta.
 *   4. (Opcional) Para adjuntar una guía, súbala a Drive y pegue su
 *      identificador (está en el enlace del archivo) en GUIDE_DRIVE_FILE_ID.
 *   5. En Configuración del proyecto (engranaje) > Propiedades del script,
 *      agregue la propiedad SAC_TEAM_CC con los correos que irán en copia,
 *      por ejemplo: Nombre <correo@ieee.org>, equipo@ieee.org
 *   6. Prueba: con DRY_RUN = true, ejecute sendOutreachEmails. No envía nada;
 *      en el registro de ejecución aparecen destinatarios y asuntos.
 *   7. Envío real: cambie a DRY_RUN = false y ejecute otra vez.
 *
 * Puede ejecutarlo varias veces: omite las filas que ya tienen fecha en
 * "Sent At" y las que no tienen a quién escribirle ("Recipient Count" en 0),
 * que necesitan contacto por otro medio.
 *
 * Gmail limita los envíos por día. Con una cuenta personal puede tomar más
 * de un día; continúe al día siguiente ejecutándolo de nuevo.
 */

var DRY_RUN = true;
var RESPONSE_DEADLINE_TEXT = 'TODO: set this, e.g. "26 de agosto de 2026"';
var GUIDE_DRIVE_FILE_ID = ''; // optional — leave blank to send without an attachment
var SHEET_NAME = 'Outreach';
var SENDER_NAME = 'SAC – Conexiones IEEE Sección Colombia';
// Set via Project Settings > Script Properties (key "SAC_TEAM_CC") — see step 5.
// Never hardcode real names/emails here: this file is committed to git.
var SAC_TEAM_CC = PropertiesService.getScriptProperties().getProperty('SAC_TEAM_CC') || '';

var OU_TYPE_LABELS = {
  'Student Branch': 'Rama Estudiantil',
  'Student Branch Chapter': 'Capítulo de Rama Estudiantil',
  'Affinity Group': 'Grupo de Afinidad',
};

function sendOutreachEmails() {
  if (!SAC_TEAM_CC) throw new Error('SAC_TEAM_CC Script Property is not set, see step 5.');

  var sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SHEET_NAME);
  if (!DRY_RUN && RESPONSE_DEADLINE_TEXT.indexOf('TODO') !== -1) throw new Error('RESPONSE_DEADLINE_TEXT is not set, see step 3.');
  if (!sheet) throw new Error('No sheet named "' + SHEET_NAME + '" found, see step 1.');

  var data = sheet.getDataRange().getValues();
  var headers = data[0];
  var col = {};
  headers.forEach(function (h, i) { col[h] = i; });

  // Checked before the first send: a tab made from another list must not be emailed.
  ['OU Name', 'OU Type', 'Missing Requirements', 'All Recipient Emails'].forEach(function (h) {
    if (col[h] === undefined) throw new Error('Column "' + h + '" not found in "' + SHEET_NAME + '", see step 1.');
  });
  data.slice(1).forEach(function (row, i) {
    if (row[col['All Recipient Emails']] && !OU_TYPE_LABELS[row[col['OU Type']]]) {
      throw new Error('Unknown OU Type "' + row[col['OU Type']] + '" in row ' + (i + 2) + '.');
    }
  });

  var sentCol = col['Sent At'];
  if (sentCol === undefined) {
    sentCol = headers.length;
    sheet.getRange(1, sentCol + 1).setValue('Sent At');
  }

  var attachments = [];
  if (GUIDE_DRIVE_FILE_ID) {
    attachments.push(DriveApp.getFileById(GUIDE_DRIVE_FILE_ID).getBlob());
  }

  var sentCount = 0;
  var skippedCount = 0;

  for (var r = 1; r < data.length; r++) {
    var row = data[r];
    if (row[sentCol]) { skippedCount++; continue; }

    var recipients = String(row[col['All Recipient Emails']] || '').trim();
    if (!recipients) { skippedCount++; continue; }

    var ouName = row[col['OU Name']];
    var ouType = row[col['OU Type']];
    var missingRequirements = String(row[col['Missing Requirements']] || '');
    var subject = 'Proceso de revitalización – ' + OU_TYPE_LABELS[ouType] + ' (' + ouName + ')';
    var htmlBody = buildEmailBody(ouName, ouType, missingRequirements);

    if (DRY_RUN) {
      Logger.log('[DRY RUN] To: ' + recipients + '\nCc: ' + SAC_TEAM_CC + '\nSubject: ' + subject);
    } else {
      GmailApp.sendEmail(recipients, subject, stripHtml(htmlBody), {
        htmlBody: htmlBody,
        cc: SAC_TEAM_CC,
        attachments: attachments,
        name: SENDER_NAME,
      });
      sheet.getRange(r + 1, sentCol + 1).setValue(new Date());
    }
    sentCount++;
  }

  Logger.log((DRY_RUN ? '[DRY RUN] ' : '') + 'Processed ' + sentCount + ' OU(s), skipped ' + skippedCount + ' (already sent or no contactable recipients).');
}

function buildEmailBody(ouName, ouType, missingRequirements) {
  var missingItems = missingRequirements
    ? missingRequirements.split(';').map(function (s) { return s.trim(); }).filter(String)
    : [];
  var missingList = missingItems.map(function (item) { return '<li>' + escapeHtml(item) + '</li>'; }).join('');

  return ''
    + '<p>Estimados Presidentes, Officers, Consejeros y miembros de ' + escapeHtml(ouName) + ' (' + OU_TYPE_LABELS[ouType] + '),</p>'
    + '<p>Desde el SAC–Conexiones de IEEE Sección Colombia estamos revisando la vitalidad de las Ramas Estudiantiles, sus Capítulos y Grupos de Afinidad, conforme al IEEE MGA Operations Manual. Su unidad actualmente no cumple con:</p>'
    + '<ul>' + missingList + '</ul>'
    + '<p>Por favor respondan este correo a más tardar el ' + RESPONSE_DEADLINE_TEXT + ', indicando si continuarán con el proceso de fortalecimiento y reactivación de la unidad, o si esta no continuará con sus actividades.'
    // The closure notice was only ever agreed for Chapters.
    + (ouType === 'Student Branch Chapter' ? ' De no recibir respuesta dentro del plazo, el capítulo se considerará sin intención de continuidad y se iniciará el proceso de cierre conforme a los lineamientos de IEEE.' : '')
    + '</p>'
    + '<p>Con gusto los apoyamos con asesoría y orientación para cumplir estos requisitos'
    + (GUIDE_DRIVE_FILE_ID ? '; adjuntamos una guía de referencia' : '') + '.</p>'
    + '<p>Cordialmente,<br>' + SENDER_NAME + '</p>';
}

function escapeHtml(text) {
  return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function stripHtml(html) {
  return html.replace(/<\/(p|li)>/g, '\n').replace(/<[^>]+>/g, '')
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').trim();
}
