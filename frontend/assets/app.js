const API = '/api/v1';
const state = {
  students: [], subjects: [], classes: [], participants: [], meetings: [],
  attendance: [], grades: [], attendanceRoster: [], currentPage: 'dashboard', searchTimer: null,
};
const $ = (id) => document.getElementById(id);
let csrfToken = null;

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (ch) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
}
function initials(name) { return String(name || '?').trim().split(/\s+/).slice(0,2).map(x => x[0] || '').join('').toUpperCase(); }
function number(value) { return Number(value || 0).toLocaleString('id-ID'); }
function average(items, key) {
  const values = items.map(x => x[key]).filter(x => x !== null && x !== undefined && x !== '').map(Number).filter(Number.isFinite);
  return values.length ? values.reduce((a,b) => a+b,0)/values.length : null;
}
function showToast(message, error=false) {
  const toast = $('toast'); $('toastMessage').textContent = message;
  toast.classList.toggle('error', error); toast.classList.add('show');
  clearTimeout(showToast.timer); showToast.timer = setTimeout(() => toast.classList.remove('show'), 3500);
}
async function ensureCsrfToken() {
  if (csrfToken) return csrfToken;
  const response = await fetch(`${API}/auth/csrf`, { credentials:'same-origin', headers:{Accept:'application/json'} });
  if (!response.ok) throw new Error('Tidak dapat menyiapkan token keamanan. Muat ulang halaman.');
  csrfToken = (await response.json()).csrf_token; return csrfToken;
}
function showLogin(message='') {
  $('appShell').classList.remove('authenticated'); $('loginScreen').classList.add('visible');
  $('loginError').textContent = message; $('loginPassword').value = '';
}
function showApp(username='admin') {
  $('loginScreen').classList.remove('visible'); $('appShell').classList.add('authenticated');
  const userText = document.querySelector('.profile-copy strong'); if (userText) userText.textContent = username;
}
async function api(path, options={}) {
  const method = String(options.method || 'GET').toUpperCase();
  const headers = new Headers(options.headers || {}); headers.set('Accept','application/json');
  if (options.body && !headers.has('Content-Type')) headers.set('Content-Type','application/json');
  if (!['GET','HEAD','OPTIONS'].includes(method)) headers.set('X-CSRF-Token', await ensureCsrfToken());
  const response = await fetch(`${API}${path}`, {...options, method, headers, credentials:'same-origin'});
  const raw = await response.text(); let data;
  try { data = raw ? JSON.parse(raw) : null; } catch { data = raw; }
  if (!response.ok) {
    if (response.status === 401 && path !== '/auth/login') showLogin('Sesi berakhir. Silakan masuk kembali.');
    const detail = data?.detail;
    throw new Error(typeof detail === 'string' ? detail : (detail?.message || `Permintaan gagal (HTTP ${response.status})`));
  }
  return data;
}
async function initializeAuthentication() {
  try { await ensureCsrfToken(); const me = await api('/auth/me'); showApp(me.username || 'admin'); await refreshAll(); }
  catch { showLogin(); }
}
async function handleLogin(event) {
  event.preventDefault(); const button=$('loginSubmit'); $('loginError').textContent=''; button.disabled=true; button.textContent='Memeriksa…';
  try {
    const token=await ensureCsrfToken();
    const response=await fetch(`${API}/auth/login`,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','Accept':'application/json','X-CSRF-Token':token},body:JSON.stringify({username:$('loginUsername').value.trim(),password:$('loginPassword').value})});
    const data=await response.json(); if(!response.ok) throw new Error(data?.detail || `Login gagal (HTTP ${response.status})`);
    csrfToken=data.csrf_token; showApp(data.username || 'admin'); await refreshAll();
  } catch(err) { $('loginError').textContent=err.message || 'Login gagal. Periksa username dan kata sandi.'; }
  finally { button.disabled=false; button.innerHTML='Masuk ke Dashboard <span>→</span>'; }
}
async function handleLogout() {
  try { await api('/auth/logout',{method:'POST'}); csrfToken=null; await ensureCsrfToken(); showLogin('Anda sudah keluar dari dashboard.'); }
  catch(err) { showToast(err.message,true); }
}
function statusClass(status) { return status==='Aktif'?'status-active':status==='Cuti'?'status-cuti':'status-lulus'; }
function fillSelect(element, items, valueKey, labelFn, placeholder='Pilih data') {
  const previous = element.value;
  element.innerHTML = `<option value="">${escapeHtml(placeholder)}</option>` + items.map(item=>`<option value="${Number(item[valueKey])}">${escapeHtml(labelFn(item))}</option>`).join('');
  if (items.some(item=>String(item[valueKey])===previous)) element.value=previous;
}
function studentRows(items, compact=false) {
  if(!items.length) return `<tr><td colspan="${compact?5:8}" class="empty-cell">Tidak ada data mahasiswa yang cocok.</td></tr>`;
  return items.map((s,index)=>`<tr>${compact?'':`<td>${index+1}</td>`}<td><div class="student-cell"><span class="student-avatar">${escapeHtml(initials(s.nama_lengkap))}</span><span><span class="student-name">${escapeHtml(s.nama_lengkap)}</span><small class="student-sub">ID #${escapeHtml(s.id_mahasiswa)}</small></span></div></td><td>${escapeHtml(s.nim)}</td>${compact?'':`<td>${escapeHtml(s.email||'—')}</td>`}<td>${escapeHtml(s.program_studi)}</td><td>${escapeHtml(s.angkatan)}</td><td><span class="status-badge ${statusClass(s.status_mahasiswa)}">${escapeHtml(s.status_mahasiswa)}</span></td>${compact?'':`<td><div class="row-actions"><button class="row-action edit-student" data-id="${Number(s.id_mahasiswa)}" title="Ubah">✎</button><button class="row-action danger delete-student" data-id="${Number(s.id_mahasiswa)}" title="Hapus">×</button></div></td>`}</tr>`).join('');
}
async function loadStudents(q='') {
  const query=q?`?q=${encodeURIComponent(q)}&limit=100&offset=0`:'?limit=100&offset=0';
  const result=await api(`/mahasiswa${query}`); state.students=result.data||[]; renderStudents(); renderDashboard();
}
async function loadSubjects() {
  const result=await api('/mata-kuliah'); state.subjects=result.data||[]; renderSubjects();
  fillSelect($('classSubject'),state.subjects,'id_mk',x=>`${x.kode_mk} · ${x.nama_mk}`,'Pilih mata kuliah');
}
async function loadClasses() {
  const result=await api('/kelas'); state.classes=result.data||[]; renderClasses();
  const label=x=>`${x.nama_mk} · Kelas ${x.kode_kelas} (${x.semester_akademik} ${x.tahun_ajaran})`;
  fillSelect($('participantClass'),state.classes,'id_kelas',label,'Pilih kelas');
  fillSelect($('meetingClass'),state.classes,'id_kelas',label,'Pilih kelas');
  fillSelect($('attendanceClass'),state.classes,'id_kelas',label,'Pilih kelas');
  fillSelect($('gradeClass'),state.classes,'id_kelas',label,'Pilih kelas');
}
async function loadParticipants(classId=$('participantClass').value) {
  if(!classId){state.participants=[];$('participantsTable').innerHTML='<tr><td colspan="3" class="empty-cell">Pilih kelas untuk melihat peserta.</td></tr>';return;}
  const result=await api(`/kelas/${classId}/peserta`); state.participants=result.data||[]; renderParticipants();
}
async function loadMeetings(classId=$('meetingClass').value) {
  if(!classId){state.meetings=[];$('meetingList').innerHTML='<p class="empty-cell">Pilih kelas untuk melihat pertemuan.</p>';return;}
  const result=await api(`/kelas/${classId}/pertemuan`); state.meetings=result.data||[]; renderMeetings();
}
async function loadAttendance(classId=$('attendanceClass').value || '1') {
  if(!classId)return;
  const result=await api(`/kelas/${classId}/presensi/rekap`); state.attendance=result.data||[]; renderAttendance(); renderDashboard();
}
async function loadAttendanceMeetings() {
  const classId=$('attendanceClass').value; if(!classId){fillSelect($('attendanceMeeting'),[],'id_pertemuan',()=>'', 'Pilih pertemuan');return;}
  const result=await api(`/kelas/${classId}/pertemuan`);
  fillSelect($('attendanceMeeting'),result.data||[],'id_pertemuan',x=>`Pertemuan ${x.pertemuan_ke} · ${x.tanggal}${x.materi?' · '+x.materi:''}`,'Pilih pertemuan');
  $('attendanceInputTable').innerHTML='<tr><td colspan="4" class="empty-cell">Pilih pertemuan, lalu klik Muat Peserta.</td></tr>';
}
async function loadGrades(classId=$('gradeClass').value || '1') {
  if(!classId)return;
  const result=await api(`/kelas/${classId}/nilai`); state.grades=result.data||[]; renderGrades(); renderDashboard();
}
function renderStudents() {
  $('studentsTable').innerHTML=studentRows(state.students,false); $('recentStudents').innerHTML=studentRows(state.students.slice(0,4),true);
  $('studentListInfo').textContent=`${number(state.students.length)} data mahasiswa ditampilkan`;
  $('studentCountBottom').textContent=`Menampilkan ${number(state.students.length)} mahasiswa`; $('navStudentCount').textContent=number(state.students.length);
}
function renderSubjects() {
  $('subjectInfo').textContent=`${number(state.subjects.length)} mata kuliah terdaftar`;
  $('subjectsTable').innerHTML=state.subjects.length?state.subjects.map(x=>`<tr><td><b>${escapeHtml(x.kode_mk)}</b></td><td>${escapeHtml(x.nama_mk)}</td><td>${x.sks}</td><td>${x.semester_rekomendasi??'—'}</td><td><div class="row-actions"><button class="row-action edit-subject" data-id="${x.id_mk}" title="Ubah">✎</button><button class="row-action danger delete-subject" data-id="${x.id_mk}" title="Hapus">×</button></div></td></tr>`).join(''):'<tr><td colspan="5" class="empty-cell">Belum ada mata kuliah.</td></tr>';
}
function renderClasses() {
  $('classInfo').textContent=`${number(state.classes.length)} kelas dibuka`;
  $('classesTable').innerHTML=state.classes.length?state.classes.map(x=>`<tr><td><b>${escapeHtml(x.kode_mk)}</b><br><small>${escapeHtml(x.nama_mk)}</small></td><td>${escapeHtml(x.kode_kelas)}</td><td>${escapeHtml(x.semester_akademik)} ${escapeHtml(x.tahun_ajaran)}</td><td>${escapeHtml(x.nama_dosen)}</td><td>${number(x.jumlah_peserta)} / ${number(x.kapasitas)}</td><td><div class="row-actions"><button class="row-action edit-class" data-id="${x.id_kelas}" title="Ubah">✎</button><button class="row-action danger delete-class" data-id="${x.id_kelas}" title="Hapus">×</button></div></td></tr>`).join(''):'<tr><td colspan="6" class="empty-cell">Belum ada kelas.</td></tr>';
}
function renderParticipants() {
  $('participantsTable').innerHTML=state.participants.length?state.participants.map(x=>`<tr><td><b>${escapeHtml(x.nama_lengkap)}</b><br><small>${escapeHtml(x.nim)}</small></td><td><span class="status-badge ${x.status_peserta==='Aktif'?'status-active':'status-cuti'}">${escapeHtml(x.status_peserta)}</span></td><td>${x.status_peserta==='Aktif'?`<button class="row-action danger withdraw-participant" data-id="${x.id_peserta_kelas}" title="Nonaktifkan peserta">−</button>`:`<button class="row-action restore-participant" data-id="${x.id_peserta_kelas}" title="Aktifkan peserta">↻</button>`}</td></tr>`).join(''):'<tr><td colspan="3" class="empty-cell">Belum ada peserta pada kelas ini.</td></tr>';
}
function renderMeetings() {
  $('meetingList').innerHTML=state.meetings.length?state.meetings.map(x=>{
    const attendanceCount=Number(x.jumlah_presensi||0);
    const hasAttendance=attendanceCount>0;
    const attendanceLabel=hasAttendance?` · ${number(attendanceCount)} catatan presensi`:' · Belum ada presensi';
    const deleteTitle=hasAttendance?'Tidak dapat dihapus karena sudah memiliki catatan presensi':'Hapus pertemuan';
    return `<div class="meeting-item"><span class="meeting-number">${number(x.pertemuan_ke)}</span><span class="meeting-copy"><b>Pertemuan ${number(x.pertemuan_ke)}</b><small>${escapeHtml(x.tanggal)} · ${escapeHtml(x.materi||'Materi belum diisi')}${attendanceLabel}</small></span><button type="button" class="row-action danger delete-meeting" data-id="${Number(x.id_pertemuan)}" ${hasAttendance?'disabled aria-disabled="true"':''} title="${deleteTitle}" aria-label="${deleteTitle}">×</button></div>`;
  }).join(''):'<p class="empty-cell">Belum ada pertemuan pada kelas ini.</p>';
}
function renderAttendance() {
  const sum=state.attendance.reduce((a,r)=>{a.hadir+=Number(r.hadir||0);a.izin+=Number(r.izin||0);a.sakit+=Number(r.sakit||0);a.alpa+=Number(r.alpa||0);a.total+=Number(r.total_catatan||0);return a;},{hadir:0,izin:0,sakit:0,alpa:0,total:0});
  $('attendancePresent').textContent=number(sum.hadir);$('attendancePermit').textContent=number(sum.izin);$('attendanceSick').textContent=number(sum.sakit);$('attendanceAbsent').textContent=number(sum.alpa);
  $('attendanceTable').innerHTML=state.attendance.length?state.attendance.map(r=>`<tr><td><div class="student-cell"><span class="student-avatar">${escapeHtml(initials(r.nama_lengkap))}</span><span class="student-name">${escapeHtml(r.nama_lengkap)}</span></div></td><td>${escapeHtml(r.nim)}</td><td>${number(r.hadir)}</td><td>${number(r.izin)}</td><td>${number(r.sakit)}</td><td>${number(r.alpa)}</td><td><strong>${number(r.total_catatan)}</strong></td></tr>`).join(''):'<tr><td colspan="7" class="empty-cell">Belum ada data rekap presensi untuk kelas ini.</td></tr>';
  const total=sum.hadir+sum.izin+sum.sakit+sum.alpa, palette=['#45bfa8','#6d8ce8','#e9b75d','#e47f91'], keys=['hadir','izin','sakit','alpa'];let cursor=0;
  const segments=keys.map((key,i)=>{const size=total?sum[key]/total*360:0;const segment=`${palette[i]} ${cursor}deg ${cursor+size}deg`;cursor+=size;return segment;});
  $('attendanceDonut').style.background=total?`conic-gradient(${segments.join(',')})`:'#e7edf5';$('attendanceTotal').textContent=number(total);
  $('attendanceLegend').innerHTML=keys.map((key,i)=>`<div class="legend-row"><span class="legend-label"><i class="legend-swatch" style="background:${palette[i]}"></i>${key[0].toUpperCase()+key.slice(1)}</span><b>${number(sum[key])}</b></div>`).join('');
}
function renderGrades() {
  const values=state.grades.filter(r=>r.nilai_akhir!==null&&r.nilai_akhir!==undefined&&r.nilai_akhir!=='').map(r=>Number(r.nilai_akhir)).filter(Number.isFinite);
  $('gradeCount').textContent=number(state.grades.filter(r=>r.nilai_akhir!==null).length);
  $('gradeAverage').textContent=values.length?average(state.grades,'nilai_akhir').toFixed(1):'—';
  $('gradeHighest').textContent=values.length?Math.max(...values).toFixed(1):'—';
  $('gradesTable').innerHTML=state.grades.length?state.grades.map(r=>`<tr data-participant="${r.id_peserta_kelas}"><td><div class="student-cell"><span class="student-avatar">${escapeHtml(initials(r.nama_lengkap))}</span><span class="student-name">${escapeHtml(r.nama_lengkap)}</span></div></td><td>${escapeHtml(r.nim)}</td>${['nilai_tugas','nilai_uts','nilai_uas','nilai_akhir'].map(key=>`<td><input class="grade-field" data-field="${key}" aria-label="${key}" type="number" min="0" max="100" step="0.01" value="${r[key]??''}" placeholder="—"></td>`).join('')}<td><input class="grade-field grade-letter-input" data-field="nilai_huruf" maxlength="2" aria-label="Nilai huruf" value="${escapeHtml(r.nilai_huruf||'')}" placeholder="A"></td><td><button class="primary-button small-save save-grade" data-id="${r.id_peserta_kelas}">Simpan</button></td></tr>`).join(''):'<tr><td colspan="8" class="empty-cell">Belum ada peserta aktif pada kelas ini.</td></tr>';
}
function renderDashboard() {
  $('statStudents').textContent=number(state.students.length);$('statActive').textContent=number(state.students.filter(s=>s.status_mahasiswa==='Aktif').length);
  $('statAttendance').textContent=number(state.attendance.reduce((n,r)=>n+Number(r.total_catatan||0),0));const avg=average(state.grades,'nilai_akhir');$('statAverage').textContent=avg===null?'—':avg.toFixed(1);
}
function goTo(page) {
  state.currentPage=page;document.querySelectorAll('.page-view').forEach(el=>el.classList.toggle('active',el.id===`page-${page}`));
  document.querySelectorAll('.nav-item').forEach(el=>el.classList.toggle('active',el.dataset.page===page));
  $('breadcrumbCurrent').textContent=({dashboard:'Dashboard',mahasiswa:'Data Mahasiswa',matakuliah:'Mata Kuliah',kelas:'Kelas & Peserta',presensi:'Presensi',nilai:'Nilai'})[page]||'Dashboard';$('sidebar').classList.remove('open');
  if(page==='mahasiswa')loadStudents($('studentSearch').value).catch(e=>showToast(e.message,true));
  if(page==='matakuliah')loadSubjects().catch(e=>showToast(e.message,true));
  if(page==='kelas'){Promise.all([loadSubjects(),loadClasses(),loadStudents()]).then(()=>{if($('participantClass').value)loadParticipants();if($('meetingClass').value)loadMeetings();}).catch(e=>showToast(e.message,true));}
  if(page==='presensi')Promise.all([loadAttendance($('attendanceClass').value),loadAttendanceMeetings()]).catch(e=>showToast(e.message,true));
  if(page==='nilai')loadGrades($('gradeClass').value).catch(e=>showToast(e.message,true));
}
function openModal(student=null) {
  $('studentForm').reset();$('studentId').value=student?.id_mahasiswa||'';$('modalTitle').textContent=student?'Ubah Data Mahasiswa':'Tambah Mahasiswa';
  $('studentNim').value=student?.nim||'';$('studentName').value=student?.nama_lengkap||'';$('studentEmail').value=student?.email||'';$('studentProgram').value=student?.program_studi||'Teknik Informatika';$('studentYear').value=student?.angkatan||2026;$('studentStatus').value=student?.status_mahasiswa||'Aktif';
  $('studentModal').classList.add('open');$('studentModal').setAttribute('aria-hidden','false');setTimeout(()=>$('studentNim').focus(),50);
}
function closeModal(){$('studentModal').classList.remove('open');$('studentModal').setAttribute('aria-hidden','true');}
async function submitStudent(event){
  event.preventDefault();const id=$('studentId').value;const payload={nim:$('studentNim').value.trim(),nama_lengkap:$('studentName').value.trim(),email:$('studentEmail').value.trim()||null,program_studi:$('studentProgram').value.trim(),angkatan:Number($('studentYear').value),status_mahasiswa:$('studentStatus').value};
  if(payload.angkatan<2000||payload.angkatan>2100){showToast('Angkatan harus berada pada rentang 2000–2100.',true);return;}
  const button=$('saveStudentButton');button.disabled=true;button.textContent='Menyimpan…';
  try{await api(id?`/mahasiswa/${id}`:'/mahasiswa',{method:id?'PUT':'POST',body:JSON.stringify(payload)});closeModal();await loadStudents($('studentSearch').value);showToast(id?'Data mahasiswa diperbarui.':'Mahasiswa berhasil ditambahkan.');}
  catch(e){showToast(e.message,true);}finally{button.disabled=false;button.textContent='Simpan Data';}
}
async function handleStudentTableAction(event){
  const edit=event.target.closest('.edit-student'),del=event.target.closest('.delete-student');
  if(edit){const item=state.students.find(x=>Number(x.id_mahasiswa)===Number(edit.dataset.id));if(item)openModal(item);}
  if(del){const item=state.students.find(x=>Number(x.id_mahasiswa)===Number(del.dataset.id));if(!item||!confirm(`Hapus ${item.nama_lengkap} (${item.nim})? Penghapusan ditolak jika masih terkait data akademik.`))return;try{await api(`/mahasiswa/${item.id_mahasiswa}`,{method:'DELETE'});await loadStudents($('studentSearch').value);showToast('Mahasiswa berhasil dihapus.');}catch(e){showToast(e.message,true);}}
}
function resetSubjectForm(){ $('subjectForm').reset();$('subjectId').value='';$('subjectFormTitle').textContent='Tambah Mata Kuliah';$('saveSubjectButton').textContent='Simpan Mata Kuliah';$('subjectSks').value=3; }
async function submitSubject(event){event.preventDefault();const id=$('subjectId').value;const payload={kode_mk:$('subjectCode').value.trim(),nama_mk:$('subjectName').value.trim(),sks:Number($('subjectSks').value),semester_rekomendasi:$('subjectSemester').value?Number($('subjectSemester').value):null};try{await api(id?`/mata-kuliah/${id}`:'/mata-kuliah',{method:id?'PUT':'POST',body:JSON.stringify(payload)});resetSubjectForm();await loadSubjects();await loadClasses();showToast('Mata kuliah berhasil disimpan.');}catch(e){showToast(e.message,true);}}
async function handleSubjectTableAction(event){const edit=event.target.closest('.edit-subject'),del=event.target.closest('.delete-subject');if(edit){const x=state.subjects.find(x=>x.id_mk===Number(edit.dataset.id));if(x){$('subjectId').value=x.id_mk;$('subjectCode').value=x.kode_mk;$('subjectName').value=x.nama_mk;$('subjectSks').value=x.sks;$('subjectSemester').value=x.semester_rekomendasi??'';$('subjectFormTitle').textContent='Ubah Mata Kuliah';$('saveSubjectButton').textContent='Perbarui Mata Kuliah';$('subjectCode').focus();}}if(del){if(!confirm('Hapus mata kuliah ini? Jika sudah memiliki kelas, penghapusan akan ditolak.'))return;try{await api(`/mata-kuliah/${del.dataset.id}`,{method:'DELETE'});await loadSubjects();await loadClasses();showToast('Mata kuliah dihapus.');}catch(e){showToast(e.message,true);}}}
function resetClassForm(){$('classForm').reset();$('classId').value='';$('classFormTitle').textContent='Buat Kelas';$('saveClassButton').textContent='Simpan Kelas';$('classYear').value='2026/2027';$('classCapacity').value=40;}
async function submitClass(event){event.preventDefault();const id=$('classId').value;const payload={id_mk:Number($('classSubject').value),kode_kelas:$('classCode').value.trim(),semester_akademik:$('classSemester').value,tahun_ajaran:$('classYear').value.trim(),nama_dosen:$('classLecturer').value.trim(),kapasitas:Number($('classCapacity').value)};try{await api(id?`/kelas/${id}`:'/kelas',{method:id?'PUT':'POST',body:JSON.stringify(payload)});resetClassForm();await loadClasses();showToast('Data kelas berhasil disimpan.');}catch(e){showToast(e.message,true);}}
async function handleClassTableAction(event){const edit=event.target.closest('.edit-class'),del=event.target.closest('.delete-class');if(edit){const x=state.classes.find(x=>x.id_kelas===Number(edit.dataset.id));if(x){$('classId').value=x.id_kelas;$('classSubject').value=x.id_mk;$('classCode').value=x.kode_kelas;$('classSemester').value=x.semester_akademik;$('classYear').value=x.tahun_ajaran;$('classLecturer').value=x.nama_dosen;$('classCapacity').value=x.kapasitas;$('classFormTitle').textContent='Ubah Kelas';$('saveClassButton').textContent='Perbarui Kelas';$('classCode').focus();}}if(del){if(!confirm('Hapus kelas ini? Kelas yang sudah memiliki peserta/pertemuan tidak dapat dihapus.'))return;try{await api(`/kelas/${del.dataset.id}`,{method:'DELETE'});await loadClasses();showToast('Kelas berhasil dihapus.');}catch(e){showToast(e.message,true);}}}
async function submitEnroll(event){event.preventDefault();const classId=$('participantClass').value;const idMahasiswa=$('participantStudent').value;if(!classId||!idMahasiswa)return;try{await api(`/kelas/${classId}/peserta`,{method:'POST',body:JSON.stringify({id_mahasiswa:Number(idMahasiswa)})});await loadParticipants(classId);await loadClasses();showToast('Mahasiswa berhasil didaftarkan ke kelas.');}catch(e){showToast(e.message,true);}}
async function handleParticipantAction(event){const btn=event.target.closest('.withdraw-participant,.restore-participant');if(!btn)return;const status=btn.classList.contains('withdraw-participant')?'Mengundurkan Diri':'Aktif';if(!confirm(`Ubah status peserta menjadi ${status}?`))return;try{await api(`/peserta-kelas/${btn.dataset.id}/status`,{method:'PUT',body:JSON.stringify({status_peserta:status})});await loadParticipants();await loadClasses();showToast('Status peserta diperbarui.');}catch(e){showToast(e.message,true);}}
async function submitMeeting(event){event.preventDefault();const classId=$('meetingClass').value;if(!classId)return;const payload={pertemuan_ke:Number($('meetingNumber').value),tanggal:$('meetingDate').value,materi:$('meetingMaterial').value.trim()||null};try{await api(`/kelas/${classId}/pertemuan`,{method:'POST',body:JSON.stringify(payload)});$('meetingForm').reset();await loadMeetings(classId);showToast('Pertemuan berhasil ditambahkan.');}catch(e){showToast(e.message,true);}}
async function handleMeetingListAction(event){const button=event.target.closest('.delete-meeting');if(!button||button.disabled)return;const classId=$('meetingClass').value;const meeting=state.meetings.find(x=>Number(x.id_pertemuan)===Number(button.dataset.id));if(!classId||!meeting)return;const attendanceCount=Number(meeting.jumlah_presensi||0);if(attendanceCount>0){showToast('Pertemuan yang memiliki catatan presensi tidak dapat dihapus.',true);return;}if(!confirm(`Hapus Pertemuan ${meeting.pertemuan_ke} (${meeting.tanggal})? Penghapusan hanya dapat dilakukan jika belum ada catatan presensi.`))return;try{await api(`/kelas/${classId}/pertemuan/${meeting.id_pertemuan}`,{method:'DELETE'});await loadMeetings(classId);await loadAttendanceMeetings();showToast('Pertemuan berhasil dihapus.');}catch(e){showToast(e.message,true);}}
async function loadAttendanceRoster(){const classId=$('attendanceClass').value,meetingId=$('attendanceMeeting').value;if(!classId||!meetingId){showToast('Pilih kelas dan pertemuan terlebih dahulu.',true);return;}try{const result=await api(`/kelas/${classId}/pertemuan/${meetingId}/peserta-belum-presensi`);state.attendanceRoster=result.data||[];$('attendanceInputTable').innerHTML=state.attendanceRoster.length?state.attendanceRoster.map(x=>`<tr data-id="${x.id_peserta_kelas}"><td>${escapeHtml(x.nama_lengkap)}</td><td>${escapeHtml(x.nim)}</td><td><select class="attendance-status"><option>Hadir</option><option>Izin</option><option>Sakit</option><option>Alpa</option></select></td><td><input class="attendance-note" maxlength="255" placeholder="Opsional"></td></tr>`).join(''):'<tr><td colspan="4" class="empty-cell">Semua peserta aktif sudah memiliki presensi pada pertemuan ini.</td></tr>';}catch(e){showToast(e.message,true);}}
async function saveAttendanceBatch(){const classId=$('attendanceClass').value,meetingId=$('attendanceMeeting').value;const rows=[...$('attendanceInputTable').querySelectorAll('tr[data-id]')];if(!rows.length){showToast('Tidak ada peserta baru untuk disimpan.',true);return;}const items=rows.map(row=>({id_peserta_kelas:Number(row.dataset.id),status_kehadiran:row.querySelector('.attendance-status').value,keterangan:row.querySelector('.attendance-note').value.trim()||null}));try{const result=await api(`/kelas/${classId}/pertemuan/${meetingId}/presensi/batch`,{method:'POST',body:JSON.stringify({items})});showToast(`${result.jumlah} presensi berhasil disimpan dalam satu transaksi.`);await loadAttendance(classId);await loadAttendanceRoster();}catch(e){showToast(e.message,true);}}
async function saveGrade(event){const btn=event.target.closest('.save-grade');if(!btn)return;const row=btn.closest('tr'),id=Number(btn.dataset.id),payload={};for(const field of ['nilai_tugas','nilai_uts','nilai_uas','nilai_akhir']){const raw=row.querySelector(`[data-field="${field}"]`).value;payload[field]=raw===''?null:Number(raw);if(payload[field]!==null&&(!Number.isFinite(payload[field])||payload[field]<0||payload[field]>100)){showToast('Nilai harus berada pada rentang 0 sampai 100.',true);return;}}payload.nilai_huruf=row.querySelector('[data-field="nilai_huruf"]').value.trim().toUpperCase()||null;try{await api(`/nilai/${id}`,{method:'PUT',body:JSON.stringify(payload)});await loadGrades($('gradeClass').value);showToast('Nilai mahasiswa berhasil disimpan.');}catch(e){showToast(e.message,true);}}
async function refreshAll(){
  $('connectionText').textContent='Memeriksa koneksi';$('connectionDot').style.background='#e6b34e';
  try{
    const health=await api('/health');if(health.database!=='connected')throw new Error('Database tidak terhubung.');
    $('connectionText').textContent='Database terhubung';$('connectionDot').style.background='#45c9a5';
    await Promise.all([loadStudents(),loadSubjects(),loadClasses()]);
    const defaultClass=state.classes[0]?.id_kelas || '1';
    $('attendanceClass').value=String(defaultClass);$('gradeClass').value=String(defaultClass);
    await Promise.all([loadAttendance(defaultClass),loadGrades(defaultClass),loadAttendanceMeetings()]);
    fillSelect($('participantStudent'),state.students,'id_mahasiswa',x=>`${x.nim} · ${x.nama_lengkap}`,'Pilih mahasiswa');
  }catch(e){$('connectionText').textContent='Koneksi bermasalah';$('connectionDot').style.background='#df7180';showToast(e.message,true);}
}

// Event bindings
 document.querySelectorAll('.nav-item').forEach(btn=>btn.addEventListener('click',()=>goTo(btn.dataset.page)));
document.querySelectorAll('[data-go]').forEach(btn=>btn.addEventListener('click',()=>goTo(btn.dataset.go)));
$('refreshButton').addEventListener('click',refreshAll);$('studentRefresh').addEventListener('click',()=>loadStudents($('studentSearch').value).catch(e=>showToast(e.message,true)));
$('addStudentButton').addEventListener('click',()=>openModal());$('closeModal').addEventListener('click',closeModal);$('cancelModal').addEventListener('click',closeModal);$('studentModal').addEventListener('click',e=>{if(e.target===$('studentModal'))closeModal();});$('studentForm').addEventListener('submit',submitStudent);$('studentsTable').addEventListener('click',handleStudentTableAction);
$('studentSearch').addEventListener('input',()=>{clearTimeout(state.searchTimer);state.searchTimer=setTimeout(()=>loadStudents($('studentSearch').value).catch(e=>showToast(e.message,true)),350);});
$('subjectForm').addEventListener('submit',submitSubject);$('subjectsTable').addEventListener('click',handleSubjectTableAction);$('resetSubjectForm').addEventListener('click',resetSubjectForm);
$('classForm').addEventListener('submit',submitClass);$('classesTable').addEventListener('click',handleClassTableAction);$('resetClassForm').addEventListener('click',resetClassForm);
$('participantClass').addEventListener('change',e=>loadParticipants(e.target.value).catch(err=>showToast(err.message,true)));$('enrollForm').addEventListener('submit',submitEnroll);$('participantsTable').addEventListener('click',handleParticipantAction);
$('meetingClass').addEventListener('change',e=>loadMeetings(e.target.value).catch(err=>showToast(err.message,true)));$('meetingForm').addEventListener('submit',submitMeeting);$('meetingList').addEventListener('click',handleMeetingListAction);
$('attendanceClass').addEventListener('change',async()=>{await loadAttendance($('attendanceClass').value);await loadAttendanceMeetings();});$('loadAttendanceRoster').addEventListener('click',loadAttendanceRoster);$('saveAttendanceBatch').addEventListener('click',saveAttendanceBatch);
$('gradeClass').addEventListener('change',e=>loadGrades(e.target.value).catch(err=>showToast(err.message,true)));$('gradesTable').addEventListener('click',saveGrade);
$('mobileMenu').addEventListener('click',()=>$('sidebar').classList.toggle('open'));document.addEventListener('keydown',e=>{if(e.key==='Escape')closeModal();});
$('loginForm').addEventListener('submit',handleLogin);$('logoutButton').addEventListener('click',handleLogout);
$('currentDate').textContent=new Intl.DateTimeFormat('id-ID',{weekday:'long',day:'numeric',month:'long',year:'numeric'}).format(new Date());
initializeAuthentication();
