const archives = [
  {
    id: 'contract7z',
    name: '合同资料.7z',
    path: 'D:\\资料归档\\项目A\\合同资料.7z',
    total: 52430,
    failed: false,
    entries: [
      ['目录', 'docs', 'docs/', '', '2024-03-15 10:20'],
      ['目录', '合同', 'docs/合同/', '', '2024-03-15 10:22'],
      ['文件', '合同.pdf', 'docs/合同/合同.pdf', '1.2 MB', '2024-03-15 10:30'],
      ['文件', '报价.xlsx', 'docs/报价.xlsx', '328 KB', '2024-03-14 19:12'],
      ['文件', '客户名单.csv', 'docs/客户名单.csv', '84 KB', '2024-03-13 09:18'],
      ['文件', '验收记录.docx', 'docs/合同/验收记录.docx', '736 KB', '2024-03-11 16:40'],
      ['文件', '付款节点.xlsx', 'finance/付款节点.xlsx', '211 KB', '2024-03-10 11:08'],
      ['目录', '扫描件', 'docs/合同/扫描件/', '', '2024-03-09 08:12'],
      ['文件', '合同扫描件_001.jpg', 'docs/合同/扫描件/合同扫描件_001.jpg', '2.4 MB', '2024-03-09 08:14'],
      ['文件', '合同扫描件_002.jpg', 'docs/合同/扫描件/合同扫描件_002.jpg', '2.1 MB', '2024-03-09 08:15']
    ]
  },
  {
    id: 'backupzip',
    name: 'backup_2024.zip',
    path: 'D:\\资料归档\\项目A\\backup_2024.zip',
    total: 18320,
    failed: false,
    entries: [
      ['目录', 'reports', 'reports/', '', '2024-02-02 13:00'],
      ['文件', '年度报告.docx', 'reports/年度报告.docx', '2.8 MB', '2024-02-02 13:20'],
      ['文件', '系统清单.xlsx', 'reports/系统清单.xlsx', '943 KB', '2024-02-01 17:33'],
      ['目录', 'src', 'src/', '', '2024-01-29 12:10'],
      ['文件', 'main.py', 'src/main.py', '18 KB', '2024-01-29 12:11']
    ]
  },
  {
    id: 'photosrar',
    name: 'photos.rar',
    path: 'D:\\资料归档\\项目B\\photos.rar',
    total: 7402,
    failed: true,
    entries: [
      ['文件', 'IMG_001.jpg', 'camera/IMG_001.jpg', '4.1 MB', '2023-10-02 08:10'],
      ['文件', 'IMG_002.jpg', 'camera/IMG_002.jpg', '3.8 MB', '2023-10-02 08:12'],
      ['目录', 'selected', 'selected/', '', '2023-10-03 22:01']
    ]
  },
  {
    id: 'oldzip',
    name: 'old-data.zip',
    path: 'E:\\旧硬盘备份\\2023\\old-data.zip',
    total: 76168,
    failed: false,
    entries: [
      ['目录', 'archive', 'archive/', '', '2023-01-01 00:00'],
      ['文件', 'readme.txt', 'archive/readme.txt', '4 KB', '2023-01-01 00:01'],
      ['文件', '合同旧版.pdf', 'archive/contracts/合同旧版.pdf', '1.8 MB', '2022-12-21 09:44']
    ]
  }
];

const searchData = [
  ['文件', '合同.pdf', 'docs/合同/合同.pdf', '合同资料.7z', 'D:\\资料归档\\项目A\\合同资料.7z', '1.2 MB', '2024-03-15 10:30'],
  ['目录', '合同', 'docs/合同/', '合同资料.7z', 'D:\\资料归档\\项目A\\合同资料.7z', '', '2024-03-15 10:22'],
  ['文件', '合同扫描件_001.jpg', 'docs/合同/扫描件/合同扫描件_001.jpg', '合同资料.7z', 'D:\\资料归档\\项目A\\合同资料.7z', '2.4 MB', '2024-03-09 08:14'],
  ['文件', '合同扫描件_002.jpg', 'docs/合同/扫描件/合同扫描件_002.jpg', '合同资料.7z', 'D:\\资料归档\\项目A\\合同资料.7z', '2.1 MB', '2024-03-09 08:15'],
  ['压缩包', '合同资料.7z', '', '合同资料.7z', 'D:\\资料归档\\项目A\\合同资料.7z', '693 MB', '2024-03-15 10:35'],
  ['文件', '合同旧版.pdf', 'archive/contracts/合同旧版.pdf', 'old-data.zip', 'E:\\旧硬盘备份\\2023\\old-data.zip', '1.8 MB', '2022-12-21 09:44']
];

let selectedArchive = archives[0];
let activeTab = 'content';
let scanTimer = null;

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));

function badge(type) {
  const cls = type === '目录' ? 'type-dir' : type === '压缩包' ? 'type-archive' : 'type-file';
  return `<span class="type-badge ${cls}">${type}</span>`;
}

function buildTree() {
  $('#tree').innerHTML = `
    <div class="tree-node">
      <div class="tree-row" data-toggle>
        <span class="twisty">▼</span><span class="tree-name">D:\\资料归档</span><span class="tree-count">3</span>
      </div>
      <div class="tree-children">
        <div class="tree-node">
          <div class="tree-row" data-toggle>
            <span class="twisty">▼</span><span class="tree-name">项目A</span><span class="tree-count">2</span>
          </div>
          <div class="tree-children">
            ${archiveRow(archives[1])}
            ${archiveRow(archives[0])}
          </div>
        </div>
        <div class="tree-node">
          <div class="tree-row" data-toggle>
            <span class="twisty">▼</span><span class="tree-name">项目B</span><span class="tree-count">1</span>
          </div>
          <div class="tree-children">
            ${archiveRow(archives[2])}
          </div>
        </div>
      </div>
    </div>
    <div class="tree-node">
      <div class="tree-row" data-toggle>
        <span class="twisty">▼</span><span class="tree-name">E:\\旧硬盘备份</span><span class="tree-count">1</span>
      </div>
      <div class="tree-children">
        <div class="tree-node">
          <div class="tree-row" data-toggle>
            <span class="twisty">▼</span><span class="tree-name">2023</span><span class="tree-count">1</span>
          </div>
          <div class="tree-children">
            ${archiveRow(archives[3])}
          </div>
        </div>
      </div>
    </div>
  `;

  $$('.tree-row[data-toggle]').forEach(row => {
    row.addEventListener('click', () => {
      const node = row.closest('.tree-node');
      node.classList.toggle('collapsed');
      row.querySelector('.twisty').textContent = node.classList.contains('collapsed') ? '▶' : '▼';
    });
  });

  $$('.tree-row[data-archive]').forEach(row => {
    row.addEventListener('click', () => {
      const found = archives.find(item => item.id === row.dataset.archive);
      if (found) selectArchive(found.id);
    });
  });

  markSelectedArchive();
}

function archiveRow(item) {
  return `
    <div class="tree-row ${item.failed ? 'failed' : ''}" data-archive="${item.id}">
      <span class="archive-icon">📦</span>
      <span class="tree-name">${item.name}</span>
      <span class="tree-count">${item.failed ? '失败' : item.total.toLocaleString()}</span>
    </div>
  `;
}

function markSelectedArchive() {
  $$('.tree-row[data-archive]').forEach(row => {
    row.classList.toggle('active', row.dataset.archive === selectedArchive.id);
  });
}

function selectArchive(id) {
  selectedArchive = archives.find(item => item.id === id) || archives[0];
  markSelectedArchive();
  switchTab('content');
  renderContent();
  $('#runtimeState').textContent = '已载入压缩包内容';
}

function renderContent() {
  $('#contentTitle').textContent = selectedArchive.path;
  $('#contentHint').textContent = `内部条目：共 ${selectedArchive.total.toLocaleString()} 条，界面显示前 200 条`;
  $('#contentCount').textContent = Math.min(200, selectedArchive.total).toLocaleString();
  const rows = inflateRows(selectedArchive.entries, 24).slice(0, 200);
  $('#contentRows').innerHTML = rows.map(row => `
    <tr>
      <td>${badge(row[0])}</td>
      <td>${row[1]}</td>
      <td class="path-cell">${row[2]}</td>
      <td class="mono">${row[3]}</td>
      <td class="mono">${row[4]}</td>
    </tr>
  `).join('');
  const hidden = Math.max(0, selectedArchive.total - 200);
  $('#contentOverflow').textContent = hidden
    ? `还有 ${hidden.toLocaleString()} 条未在界面显示。点击“预览报告”查看完整内容。`
    : '当前压缩包内容已全部显示。';
}

function renderSearch(keyword = '') {
  const normalized = keyword.trim() || '合同';
  const total = normalized === '合同' ? 18320 : 436;
  const rows = inflateRows(searchData, 34).slice(0, 200);
  $('#searchTitle').textContent = `搜索结果：${normalized}`;
  $('#searchHint').textContent = `共命中 ${total.toLocaleString()} 条，界面显示前 ${Math.min(200, total)} 条`;
  $('#searchCount').textContent = Math.min(200, total).toLocaleString();
  $('#searchRows').innerHTML = rows.map(row => `
    <tr>
      <td>${badge(row[0])}</td>
      <td>${row[1]}</td>
      <td class="path-cell">${row[2]}</td>
      <td>${row[3]}</td>
      <td class="path-cell">${row[4]}</td>
      <td class="mono">${row[5]}</td>
      <td class="mono">${row[6]}</td>
    </tr>
  `).join('');
  const hidden = Math.max(0, total - 200);
  $('#searchOverflow').textContent = hidden
    ? `还有 ${hidden.toLocaleString()} 条未在界面显示。点击“预览报告”查看完整搜索结果。`
    : '当前搜索结果已全部显示。';
}

function inflateRows(seed, repeat) {
  const rows = [];
  for (let i = 0; i < repeat; i += 1) {
    seed.forEach((row, idx) => {
      const copy = [...row];
      if (i > 0 && copy[0] !== '目录' && copy[0] !== '压缩包') {
        const dot = copy[1].lastIndexOf('.');
        copy[1] = dot > 0 ? `${copy[1].slice(0, dot)}_${String(i).padStart(3, '0')}${copy[1].slice(dot)}` : `${copy[1]}_${i}`;
        copy[2] = copy[2].replace(copy[1].replace(`_${String(i).padStart(3, '0')}`, ''), copy[1]);
      }
      rows.push(copy);
    });
  }
  return rows;
}

function switchTab(tab) {
  activeTab = tab;
  $$('.tab').forEach(btn => btn.classList.toggle('active', btn.dataset.tab === tab));
  $('#contentView').classList.toggle('active', tab === 'content');
  $('#searchView').classList.toggle('active', tab === 'search');
}

function startScan() {
  clearInterval(scanTimer);
  let progress = 0;
  const files = ['backup_2024.zip', '合同资料.7z', 'photos.rar', 'old-data.zip'];
  $('#runtimeState').textContent = '扫描中';
  $('#currentFile').textContent = `当前处理：D:\\资料归档\\项目A\\${files[0]}`;
  scanTimer = setInterval(() => {
    progress += Math.floor(Math.random() * 9) + 4;
    if (progress >= 100) {
      progress = 100;
      clearInterval(scanTimer);
      $('#runtimeState').textContent = '扫描完成';
      $('#currentFile').textContent = '当前处理：扫描完成，数据库已更新';
      $('#archiveStat').textContent = '132';
      $('#entryStat').textContent = '176,840';
    } else {
      const file = files[Math.min(files.length - 1, Math.floor(progress / 25))];
      $('#currentFile').textContent = `当前处理：D:\\资料归档\\项目A\\${file}`;
    }
    $('#progressBar').style.width = `${progress}%`;
    $('#progressText').textContent = `${progress}%`;
  }, 260);
}

function cancelScan() {
  clearInterval(scanTimer);
  $('#runtimeState').textContent = '已取消';
  $('#currentFile').textContent = '当前处理：扫描已取消，已入库数据保留';
}

function chooseDir() {
  $('#sourceInput').value = 'K:\\资料备份\\压缩包库';
  $('#runtimeState').textContent = '已选择目录';
}

function addFile() {
  $('#sourceInput').value = '已添加 3 个压缩文件到扫描队列';
  $('#runtimeState').textContent = '文件已加入队列';
}

function previewReport() {
  const now = '20260702_153000';
  const isSearch = activeTab === 'search';
  const keyword = $('#searchInput').value.trim() || '合同';
  $('#reportModal').classList.add('open');
  $('#reportTitle').textContent = isSearch ? `搜索结果完整报告：${keyword}` : `压缩包完整内容报告：${selectedArchive.name}`;
  $('#reportPath').textContent = isSearch
    ? `%TEMP%\\zipscan_search_${now}.html`
    : `%TEMP%\\zipscan_preview_${now}.html`;
  $('#browserAddress').textContent = isSearch
    ? `file:///C:/Users/.../Temp/zipscan_search_${now}.html`
    : `file:///C:/Users/.../Temp/zipscan_preview_${now}.html`;
  $('#reportBody').innerHTML = isSearch ? buildSearchReport(keyword) : buildArchiveReport();
}

function buildArchiveReport() {
  return `
    <section class="report-hero">
      <h3>${selectedArchive.name}</h3>
      <p>该 HTML 从数据库读取完整压缩包条目生成，不受 GUI 表格 200 条显示限制影响。</p>
    </section>
    <div class="report-grid">
      <div class="report-stat"><strong>${selectedArchive.total.toLocaleString()}</strong><span>完整条目</span></div>
      <div class="report-stat"><strong>1</strong><span>压缩包</span></div>
      <div class="report-stat"><strong>ZIP/7Z/RAR</strong><span>格式识别</span></div>
      <div class="report-stat"><strong>TEMP</strong><span>临时报告</span></div>
    </div>
    <table>
      <thead><tr><th>类型</th><th>名称</th><th>内部路径</th><th>大小</th><th>修改时间</th></tr></thead>
      <tbody>
        ${inflateRows(selectedArchive.entries, 48).slice(0, 360).map(row => `
          <tr><td>${badge(row[0])}</td><td>${row[1]}</td><td class="path-cell">${row[2]}</td><td class="mono">${row[3]}</td><td class="mono">${row[4]}</td></tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function buildSearchReport(keyword) {
  return `
    <section class="report-hero">
      <h3>搜索：${keyword}</h3>
      <p>完整搜索结果由数据库重新查询生成。GUI 只预览前 200 条，HTML 报告可展示完整命中数据。</p>
    </section>
    <div class="report-grid">
      <div class="report-stat"><strong>18,320</strong><span>完整命中</span></div>
      <div class="report-stat"><strong>43</strong><span>涉及压缩包</span></div>
      <div class="report-stat"><strong>3</strong><span>命中类型</span></div>
      <div class="report-stat"><strong>TEMP</strong><span>临时报告</span></div>
    </div>
    <table>
      <thead><tr><th>类型</th><th>名称</th><th>内部路径</th><th>所属压缩包</th><th>压缩包路径</th><th>大小</th></tr></thead>
      <tbody>
        ${inflateRows(searchData, 60).slice(0, 360).map(row => `
          <tr><td>${badge(row[0])}</td><td>${row[1]}</td><td class="path-cell">${row[2]}</td><td>${row[3]}</td><td class="path-cell">${row[4]}</td><td class="mono">${row[5]}</td></tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function clearSearch() {
  $('#searchInput').value = '';
  $('#searchRows').innerHTML = '';
  $('#searchTitle').textContent = '搜索结果';
  $('#searchHint').textContent = '输入关键字后，可搜索压缩包名、内部文件名和内部目录路径';
  $('#searchCount').textContent = '0';
  $('#searchOverflow').textContent = '搜索结果将只在界面预览前 200 条，完整结果请通过 HTML 预览报告查看。';
}

function filterTree() {
  const value = $('#archiveFilter').value.trim().toLowerCase();
  $$('.tree-row[data-archive]').forEach(row => {
    const visible = !value || row.textContent.toLowerCase().includes(value);
    row.style.display = visible ? 'flex' : 'none';
  });
}

function bindEvents() {
  $('#chooseDirBtn').addEventListener('click', chooseDir);
  $('#addFileBtn').addEventListener('click', addFile);
  $('#startScanBtn').addEventListener('click', startScan);
  $('#cancelScanBtn').addEventListener('click', cancelScan);
  $('#searchBtn').addEventListener('click', () => {
    switchTab('search');
    renderSearch($('#searchInput').value);
    $('#runtimeState').textContent = '搜索完成';
  });
  $('#searchInput').addEventListener('keydown', event => {
    if (event.key === 'Enter') $('#searchBtn').click();
  });
  $('#clearBtn').addEventListener('click', clearSearch);
  $('#previewBtn').addEventListener('click', previewReport);
  $('#closeReportBtn').addEventListener('click', () => $('#reportModal').classList.remove('open'));
  $('#reportModal').addEventListener('click', event => {
    if (event.target.id === 'reportModal') $('#reportModal').classList.remove('open');
  });
  $$('.tab').forEach(btn => btn.addEventListener('click', () => switchTab(btn.dataset.tab)));
  $('#archiveFilter').addEventListener('input', filterTree);
  $('#collapseAllBtn').addEventListener('click', () => {
    const nodes = $$('.tree-node');
    const anyOpen = nodes.some(node => !node.classList.contains('collapsed'));
    nodes.forEach(node => {
      node.classList.toggle('collapsed', anyOpen);
      const twisty = node.querySelector(':scope > .tree-row .twisty');
      if (twisty) twisty.textContent = anyOpen ? '▶' : '▼';
    });
    $('#collapseAllBtn').textContent = anyOpen ? '展开' : '折叠';
  });
}

buildTree();
renderContent();
bindEvents();
