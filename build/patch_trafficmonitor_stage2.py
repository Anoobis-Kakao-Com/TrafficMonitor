# Stage 2 of the TrafficMonitor patch (runs AFTER patch_trafficmonitor.py, in the same V1.86 source folder).
#  - window height 44 px, 1/2/3 rows (R9), column separator (R12), settings window fields (R7),
#    font size / vertical margin limit (L4), unit box width that only grows (R5)
import re

def _read(path):
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig')
    crlf = '\r\n' in text
    return text.replace('\r\n', '\n'), bom, crlf

def _write(path, text, bom, crlf):
    if crlf:
        text = text.replace('\n', '\r\n')
    out = text.encode('utf-8')
    if bom:
        out = b'\xef\xbb\xbf' + out
    open(path, 'wb').write(out)

def patch(path, edits):
    text, bom, crlf = _read(path)
    for old, new in edits:
        n = text.count(old)
        if n != 1:
            raise SystemExit('PATCH FAILED: %r found %d times in %s' % (old[:60], n, path))
        text = text.replace(old, new)
    _write(path, text, bom, crlf)

def replace_between(path, start, end, new):
    text, bom, crlf = _read(path)
    if text.count(start) != 1 or text.count(end) != 1:
        raise SystemExit('PATCH FAILED: markers %r (%d) / %r (%d) in %s' % (start[:50], text.count(start), end[:50], text.count(end), path))
    a = text.index(start)
    b = text.index(end)
    if b < a:
        raise SystemExit('PATCH FAILED: marker order in %s' % path)
    text = text[:a] + new + text[b:]
    _write(path, text, bom, crlf)

def patch_utf16(path, edits, regex=False):
    raw = open(path, 'rb').read()
    text = raw.decode('utf-16')
    crlf = '\r\n' in text
    text = text.replace('\r\n', '\n')
    for old, new in edits:
        if regex:
            text, n = re.subn(old, lambda m: new, text)
        else:
            n = text.count(old)
            text = text.replace(old, new)
        if n != 1:
            raise SystemExit('PATCH FAILED: %r found %d times in %s' % (old[:60], n, path))
    if crlf:
        text = text.replace('\n', '\r\n')
    open(path, 'wb').write(b'\xff\xfe' + text.encode('utf-16-le'))

TB = 'TrafficMonitor/'

# ---------------------------------------------------------------- settings data
patch(TB + 'CommonData.h', [
    ('    bool horizontal_arrange{ true };    //水平排列\n',
     '''    bool horizontal_arrange{ true };    //水平排列
    // [patch] number of rows (1 - 3); horizontal_arrange is kept in sync (rows == 1) for old config files
    int rows{ 2 };
    int RowsClamped() const { return rows < 1 ? 1 : (rows > 3 ? 3 : rows); }
    // [patch] settings that were only available in config.ini before
    std::wstring value_pad_char{ L"\\u2025" };      // pad character(s) for empty digit positions (empty = off)
    int colon_gap{ 1 };                             // gap on both sides of the colon (pixels at 96 DPI, 0 - 30)
    // [patch] column separator
    bool separator_enable{ false };
    int separator_width{ 2 };                       // pixels at 96 DPI
    COLORREF separator_color{ RGB(128, 128, 128) };
    int separator_alpha{ 60 };                      // opacity in percent (0 - 100)
    int separator_gap{ 2 };                         // pixels between the content of a column and the separator (both sides, 0 - 30)
'''),
])

patch(TB + 'TrafficMonitor.cpp', [
    ('    m_taskbar_data.horizontal_arrange = ini.GetBool(_T("task_bar"), _T("horizontal_arrange"), false);\n',
     '''    m_taskbar_data.horizontal_arrange = ini.GetBool(_T("task_bar"), _T("horizontal_arrange"), false);
    // [patch] rows (old config files only have horizontal_arrange: true = 1 row, false = 2 rows)
    m_taskbar_data.rows = ini.GetInt(_T("task_bar"), _T("task_bar_rows"), m_taskbar_data.horizontal_arrange ? 1 : 2);
    m_taskbar_data.rows = m_taskbar_data.RowsClamped();
    m_taskbar_data.horizontal_arrange = (m_taskbar_data.rows == 1);
    m_taskbar_data.value_pad_char = ini.GetString(_T("task_bar"), _T("value_pad_char"), L"\\u2025");
    m_taskbar_data.colon_gap = ini.GetInt(_T("task_bar"), _T("colon_gap"), 1);
    if (m_taskbar_data.colon_gap < 0) m_taskbar_data.colon_gap = 0;
    if (m_taskbar_data.colon_gap > 30) m_taskbar_data.colon_gap = 30;
    m_taskbar_data.separator_enable = ini.GetBool(_T("task_bar"), _T("separator_enable"), false);
    m_taskbar_data.separator_width = ini.GetInt(_T("task_bar"), _T("separator_width"), 2);
    if (m_taskbar_data.separator_width < 1) m_taskbar_data.separator_width = 1;
    if (m_taskbar_data.separator_width > 10) m_taskbar_data.separator_width = 10;
    m_taskbar_data.separator_color = static_cast<COLORREF>(ini.GetInt(_T("task_bar"), _T("separator_color"), static_cast<int>(RGB(128, 128, 128))));
    m_taskbar_data.separator_alpha = ini.GetInt(_T("task_bar"), _T("separator_alpha"), 60);
    if (m_taskbar_data.separator_alpha < 0) m_taskbar_data.separator_alpha = 0;
    if (m_taskbar_data.separator_alpha > 100) m_taskbar_data.separator_alpha = 100;
    m_taskbar_data.separator_gap = ini.GetInt(_T("task_bar"), _T("separator_gap"), 2);
    if (m_taskbar_data.separator_gap < 0) m_taskbar_data.separator_gap = 0;
    if (m_taskbar_data.separator_gap > 30) m_taskbar_data.separator_gap = 30;
'''),
    ('    ini.WriteBool(L"task_bar", L"horizontal_arrange", m_taskbar_data.horizontal_arrange);\n',
     '''    ini.WriteBool(L"task_bar", L"horizontal_arrange", m_taskbar_data.rows == 1);
    ini.WriteInt(L"task_bar", L"task_bar_rows", m_taskbar_data.RowsClamped());
    ini.WriteString(L"task_bar", L"value_pad_char", m_taskbar_data.value_pad_char);
    ini.WriteInt(L"task_bar", L"colon_gap", m_taskbar_data.colon_gap);
    ini.WriteBool(L"task_bar", L"separator_enable", m_taskbar_data.separator_enable);
    ini.WriteInt(L"task_bar", L"separator_width", m_taskbar_data.separator_width);
    ini.WriteInt(L"task_bar", L"separator_color", static_cast<int>(m_taskbar_data.separator_color));
    ini.WriteInt(L"task_bar", L"separator_alpha", m_taskbar_data.separator_alpha);
    ini.WriteInt(L"task_bar", L"separator_gap", m_taskbar_data.separator_gap);
'''),
])

# ---------------------------------------------------------------- resource ids
patch(TB + 'resource.h', [
    ('#define IDC_MBD_TEMP_TIP_EDIT           1219\n',
     '''#define IDC_MBD_TEMP_TIP_EDIT           1219
#define IDC_TASKBAR_ROWS_STATIC         1220
#define IDC_TASKBAR_ROWS_COMBO          1221
#define IDC_VALUE_PAD_CHAR_STATIC       1222
#define IDC_VALUE_PAD_CHAR_EDIT         1223
#define IDC_COLON_GAP_STATIC            1224
#define IDC_COLON_GAP_EDIT              1225
#define IDC_SEPARATOR_ENABLE_CHECK      1226
#define IDC_SEPARATOR_WIDTH_STATIC      1227
#define IDC_SEPARATOR_WIDTH_EDIT        1228
#define IDC_SEPARATOR_COLOR_STATIC      1229
#define IDC_SEPARATOR_COLOR_EDIT        1230
#define IDC_SEPARATOR_ALPHA_STATIC      1231
#define IDC_SEPARATOR_ALPHA_EDIT        1232
#define IDC_SEPARATOR_GAP_STATIC        1233
#define IDC_SEPARATOR_GAP_EDIT          1234
'''),
    ('#define _APS_NEXT_CONTROL_VALUE         1220', '#define _APS_NEXT_CONTROL_VALUE         1235'),
])

# ---------------------------------------------------------------- dialog template (UTF-16)
patch_utf16(TB + 'TrafficMonitor.rc', [
    ('IDD_TASKBAR_SETTINGS_DIALOG DIALOGEX 0, 0, 270, 500', 'IDD_TASKBAR_SETTINGS_DIALOG DIALOGEX 0, 0, 270, 566'),
    ('                    "Button",BS_AUTOCHECKBOX | WS_TABSTOP,76,393,174,10\n',
     '''                    "Button",BS_AUTOCHECKBOX | WS_TABSTOP,76,393,174,10
    GROUPBOX        "TXT_PAD_SEPARATOR_SETTINGS",IDC_STATIC,7,496,256,62
    LTEXT           "TXT_VALUE_PAD_CHAR",IDC_VALUE_PAD_CHAR_STATIC,14,509,58,8
    EDITTEXT        IDC_VALUE_PAD_CHAR_EDIT,74,507,24,12,ES_AUTOHSCROLL
    LTEXT           "TXT_COLON_GAP",IDC_COLON_GAP_STATIC,118,509,60,8
    EDITTEXT        IDC_COLON_GAP_EDIT,180,507,24,12,ES_AUTOHSCROLL | ES_NUMBER
    CONTROL         "TXT_SEPARATOR_ENABLE",IDC_SEPARATOR_ENABLE_CHECK,"Button",BS_AUTOCHECKBOX | WS_TABSTOP,14,524,132,10
    LTEXT           "TXT_SEPARATOR_GAP",IDC_SEPARATOR_GAP_STATIC,150,526,62,8
    EDITTEXT        IDC_SEPARATOR_GAP_EDIT,214,524,24,12,ES_AUTOHSCROLL | ES_NUMBER
    LTEXT           "TXT_SEPARATOR_WIDTH",IDC_SEPARATOR_WIDTH_STATIC,14,541,44,8
    EDITTEXT        IDC_SEPARATOR_WIDTH_EDIT,60,539,22,12,ES_AUTOHSCROLL | ES_NUMBER
    LTEXT           "TXT_SEPARATOR_COLOR",IDC_SEPARATOR_COLOR_STATIC,90,541,58,8
    EDITTEXT        IDC_SEPARATOR_COLOR_EDIT,150,539,40,12,ES_AUTOHSCROLL
    LTEXT           "TXT_SEPARATOR_ALPHA",IDC_SEPARATOR_ALPHA_STATIC,198,541,40,8
    EDITTEXT        IDC_SEPARATOR_ALPHA_EDIT,240,539,20,12,ES_AUTOHSCROLL | ES_NUMBER
'''),
])
patch_utf16(TB + 'TrafficMonitor.rc', [
    (r'    CONTROL +"TXT_HORIZONTAL_ARRANGE",IDC_HORIZONTAL_ARRANGE_CHECK,\n +"Button",BS_AUTOCHECKBOX \| WS_TABSTOP,13,161,143,9\n',
     '''    LTEXT           "TXT_TASKBAR_ROWS",IDC_TASKBAR_ROWS_STATIC,13,162,40,8
    COMBOBOX        IDC_TASKBAR_ROWS_COMBO,55,160,60,40,CBS_DROPDOWNLIST | WS_VSCROLL | WS_TABSTOP
'''),
], regex=True)

# ---------------------------------------------------------------- default language (English)
patch(TB + 'language/English.ini', [
    ('TXT_VERTICAL_MARGIN = "Vertical Margin:"\n',
     '''TXT_VERTICAL_MARGIN = "Vertical Margin:"
TXT_TASKBAR_ROWS = "Rows:"
TXT_ROWS_1 = "1 row"
TXT_ROWS_2 = "2 rows"
TXT_ROWS_3 = "3 rows"
TXT_PAD_SEPARATOR_SETTINGS = "Value padding and column separator"
TXT_VALUE_PAD_CHAR = "Pad character:"
TXT_COLON_GAP = "Colon gap (px):"
TXT_SEPARATOR_ENABLE = "Show column separator"
TXT_SEPARATOR_WIDTH = "Width (px):"
TXT_SEPARATOR_COLOR = "Color (RRGGBB):"
TXT_SEPARATOR_ALPHA = "Opacity (%):"
TXT_SEPARATOR_GAP = "Side gap (px):"
TXT_TASKBAR_HEIGHT_LIMIT_NOTICE = "The height limit of the taskbar window was exceeded. The maximum settings were applied: font size <%1%>, vertical margin <%2%>."
'''),
])

# ---------------------------------------------------------------- settings window code
patch(TB + 'TaskBarSettingsDlg.cpp', [
    ('    ((CButton*)GetDlgItem(IDC_HORIZONTAL_ARRANGE_CHECK))->SetCheck(m_data.horizontal_arrange);\n',
     '''    // [patch] rows, pad character, colon gap, column separator
    {
        CComboBox* rows_combo = (CComboBox*)GetDlgItem(IDC_TASKBAR_ROWS_COMBO);
        if (rows_combo != nullptr)
        {
            rows_combo->AddString(CCommon::LoadText(L"TXT_ROWS_1"));
            rows_combo->AddString(CCommon::LoadText(L"TXT_ROWS_2"));
            rows_combo->AddString(CCommon::LoadText(L"TXT_ROWS_3"));
            rows_combo->SetCurSel(m_data.RowsClamped() - 1);
        }
        SetDlgItemText(IDC_VALUE_PAD_CHAR_EDIT, m_data.value_pad_char.c_str());
        SetDlgItemInt(IDC_COLON_GAP_EDIT, m_data.colon_gap, FALSE);
        CheckDlgButton(IDC_SEPARATOR_ENABLE_CHECK, m_data.separator_enable);
        SetDlgItemInt(IDC_SEPARATOR_WIDTH_EDIT, m_data.separator_width, FALSE);
        CString color_str;
        color_str.Format(L"%02X%02X%02X", GetRValue(m_data.separator_color), GetGValue(m_data.separator_color), GetBValue(m_data.separator_color));
        SetDlgItemText(IDC_SEPARATOR_COLOR_EDIT, color_str);
        SetDlgItemInt(IDC_SEPARATOR_ALPHA_EDIT, m_data.separator_alpha, FALSE);
        SetDlgItemInt(IDC_SEPARATOR_GAP_EDIT, m_data.separator_gap, FALSE);
    }
'''),
    ('    m_data.horizontal_arrange = (((CButton*)GetDlgItem(IDC_HORIZONTAL_ARRANGE_CHECK))->GetCheck() != 0);\n',
     '    // [patch] the check box was replaced by the rows combo box (read in OnOK)\n'),
    ('    GetDlgItemText(IDC_FONT_NAME_EDIT1, m_data.font.name);\n',
     '    GetDlgItemText(IDC_FONT_NAME_EDIT1, m_data.font.name);\n    CollectSettings();     // [patch]\n'),
    ('void CTaskBarSettingsDlg::OnOK()\n{\n',
     '''// [patch] Reads the new settings from the controls and limits font size / vertical margin to what fits into the taskbar
// window. Called by OnOK and by the "Apply" button (COptionsDlg::OnBnClickedApplyButton).
void CTaskBarSettingsDlg::CollectSettings()
{
    GetDlgItemText(IDC_FONT_NAME_EDIT1, m_data.font.name);
    // [patch] read rows, pad character, colon gap and the column separator settings
    {
        CComboBox* rows_combo = (CComboBox*)GetDlgItem(IDC_TASKBAR_ROWS_COMBO);
        if (rows_combo != nullptr && rows_combo->GetCurSel() >= 0)
            m_data.rows = rows_combo->GetCurSel() + 1;
        m_data.horizontal_arrange = (m_data.rows == 1);

        CString str;
        GetDlgItemText(IDC_VALUE_PAD_CHAR_EDIT, str);
        m_data.value_pad_char = std::wstring(str.GetString());
        if (m_data.value_pad_char.size() > 2)
            m_data.value_pad_char.resize(2);

        BOOL ok = FALSE;
        int v = static_cast<int>(GetDlgItemInt(IDC_COLON_GAP_EDIT, &ok, FALSE));
        if (ok)
            m_data.colon_gap = (v < 0 ? 0 : (v > 30 ? 30 : v));

        m_data.separator_enable = (IsDlgButtonChecked(IDC_SEPARATOR_ENABLE_CHECK) != 0);
        v = static_cast<int>(GetDlgItemInt(IDC_SEPARATOR_WIDTH_EDIT, &ok, FALSE));
        if (ok)
            m_data.separator_width = (v < 1 ? 1 : (v > 10 ? 10 : v));
        GetDlgItemText(IDC_SEPARATOR_COLOR_EDIT, str);
        str.Trim();
        if (str.GetLength() > 0 && str.GetLength() <= 6)
        {
            unsigned long rgb = wcstoul(str.GetString(), nullptr, 16);
            m_data.separator_color = RGB((rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF);
        }
        v = static_cast<int>(GetDlgItemInt(IDC_SEPARATOR_ALPHA_EDIT, &ok, FALSE));
        if (ok)
            m_data.separator_alpha = (v < 0 ? 0 : (v > 100 ? 100 : v));
        v = static_cast<int>(GetDlgItemInt(IDC_SEPARATOR_GAP_EDIT, &ok, FALSE));
        if (ok)
            m_data.separator_gap = (v < 0 ? 0 : (v > 30 ? 30 : v));
    }

    // [patch] The taskbar window has a fixed height (46 px, divided by the number of rows). Text that is taller than a
    // row sticks out of the window and is cut off. The font size is therefore limited to the largest size that fits
    // (the tallest ink of the line, including the pad character below the baseline), and then the vertical margin
    // to what is left. Negative margins move the text inwards and are not limited.
    {
        const int dpi = theApp.GetDpi();
        int win_h = MulDiv(46, dpi, 96);
        HWND h_tray = ::FindWindow(L"Shell_TrayWnd", nullptr);
        CRect rc_tray;
        if (h_tray != nullptr && ::GetWindowRect(h_tray, &rc_tray) && rc_tray.Height() > 0 && rc_tray.Height() < win_h)
            win_h = rc_tray.Height();
        int row_h = (win_h + m_data.RowsClamped() - 1) / m_data.RowsClamped();       // same rule as the taskbar window: rounded up,
        if (rc_tray.Height() > 0 && row_h * m_data.RowsClamped() > rc_tray.Height())      // but never higher than the taskbar
            row_h = rc_tray.Height() / m_data.RowsClamped();

        CClientDC dc(this);
        auto line_height = [&](int size) -> int
        {
            FontInfo fi = m_data.font;
            fi.size = size;
            CFont font;
            fi.Create(font, dpi);
            CFont* old_font = dc.SelectObject(&font);
            TEXTMETRIC tm{};
            dc.GetTextMetrics(&tm);
            int extra = 0;      // how far the pad character sticks out below the line
            if (!m_data.value_pad_char.empty())
            {
                GLYPHMETRICS gm{};
                MAT2 mat{ {0, 1}, {0, 0}, {0, 0}, {0, 1} };
                DWORD r = ::GetGlyphOutlineW(dc.GetSafeHdc(), m_data.value_pad_char[0], GGO_METRICS, &gm, 0, nullptr, &mat);
                if (r != GDI_ERROR)
                {
                    int below = static_cast<int>(gm.gmBlackBoxY) - gm.gmptGlyphOrigin.y;
                    if (below > tm.tmDescent)
                        extra = below - tm.tmDescent;
                }
            }
            dc.SelectObject(old_font);
            return tm.tmHeight + 2 * extra + 1;     // +1: GDI and Direct2D round the line height differently
        };

        const int requested_size = m_data.font.size;
        int size = requested_size;
        while (size > MIN_FONT_SIZE && line_height(size) > row_h)
            --size;
        int max_margin = row_h - line_height(size);
        if (max_margin < 0)
            max_margin = 0;
        max_margin = max_margin * 96 / dpi;       // the setting is in pixels at 96 DPI
        int margin = m_data.vertical_margin;
        if (margin > max_margin)
            margin = max_margin;
        if (size != requested_size || margin != m_data.vertical_margin)
        {
            m_data.font.size = size;
            m_data.vertical_margin = margin;
            m_font_size_edit.SetValue(size);
            m_vertical_margin_edit.SetValue(margin);
            MessageBox(CCommon::LoadTextFormat(L"TXT_TASKBAR_HEIGHT_LIMIT_NOTICE", { size, margin }), NULL, MB_OK | MB_ICONINFORMATION);
        }
    }
}

void CTaskBarSettingsDlg::OnOK()
{
'''),
])


patch(TB + 'TaskBarSettingsDlg.h', [
    ('    virtual void OnOK();\n', '    void CollectSettings();     // [patch] read the new settings / apply the height limit (also used by "Apply")\n    virtual void OnOK();\n'),
])
patch(TB + 'OptionsDlg.cpp', [
    ('void COptionsDlg::OnBnClickedApplyButton()\n{\n', 'void COptionsDlg::OnBnClickedApplyButton()\n{\n    m_tab2_dlg.CollectSettings();      // [patch] the "Apply" button has to see the same settings as "OK"\n'),
])

# ---------------------------------------------------------------- taskbar window
D = TB + 'TaskBarDlg.cpp'

# the pad glyph compensation of stage 1 did not help; the limit above replaces it
patch(D, [
    ('                int overflow = PadBottomOverflow(pDC, font, pad, rect_value, win_h);\n',
     '                int overflow = 0;     // the limit is enforced when the settings are applied (CTaskBarSettingsDlg::OnOK)\n'),
])

patch(D, [
    ('        int pad_w = pDC->GetTextExtent(pad.c_str(), static_cast<int>(pad.size())).cx;\n        pDC->SelectObject(old_font);\n',
     '        int pad_w = pDC->GetTextExtent(pad.c_str(), static_cast<int>(pad.size())).cx;\n        int digit_w = pDC->GetTextExtent(_T("0"), 1).cx;      // [patch] one fill character per digit\n        if (digit_w < 1)\n            digit_w = 1;\n        pDC->SelectObject(old_font);\n'),
])

# colon gap and pad character now come from the settings
replace_between(D, 'static int ColonGap()\n{\n    static bool loaded = false;', '// [patch] Left bearing (a), ink width (b) and right bearing (c)',
'''static int ColonGap()
{
    int gap = theApp.m_taskbar_data.colon_gap;
    if (gap < 0)
        gap = 0;
    if (gap > 30)
        gap = 30;
    return theApp.DPI(gap);
}

''')
replace_between(D, 'static const std::wstring& ValuePadChars()\n{', '// [patch] How many pixels the ink of the pad glyph',
'''static const std::wstring& ValuePadChars()
{
    return theApp.m_taskbar_data.value_pad_char;
}

''')

# widest unit that was really shown (R5); cleared when the settings are applied
patch(D, [
    ('void CTaskBarDlg::SetTextFont()\n{\n',
     '''// [patch] The widest unit text that was really shown for every item. The unit box of an item is as wide as that
// (it only grows, so the window does not jump around), instead of the widest possible sample unit.
static std::map<std::wstring, int>& UnitHighWater()
{
    static std::map<std::wstring, int> widths;
    return widths;
}

void CTaskBarDlg::SetTextFont()
{
'''),
    ('void CTaskBarDlg::ApplySettings()\n{\n    SetTextFont();\n',
     'void CTaskBarDlg::ApplySettings()\n{\n    UnitHighWater().clear();\n    SetTextFont();\n'),
])

# DrawInfo: rows and column separators
patch(D, [
    ('    auto last_iter = m_item_widths.begin();\n',
     '''    auto last_iter = m_item_widths.begin();
    // [patch] text metrics for the column separator: height of the digits and where their middle is (relative to the
    // middle of the line of text); the separator is as high as the TEXT, not as high as the window
    int ink_h = 0;
    float ink_off = 0;
    TextInkMetrics(pDC, &m_font, ink_h, ink_off);
    // column separator: a vertical line in the middle of the gap between two columns (the gap is measured from the
    // content of the column). 1 row: from 20% to 80% of the height of the text, centered on the text. 2 or 3 rows:
    // from the middle of the text of the first row to the middle of the text of the last row.
    auto draw_separator = [&](int column_right, int rows_count)
    {
        const auto& sd = theApp.m_taskbar_data;
        if (!sd.separator_enable || sd.separator_width <= 0)
            return;
        const int w = max(1, DPI(sd.separator_width));
        const int x = column_right + DPI(sd.separator_gap);
        int y1, y2;
        if (rows_count <= 1)
        {
            const float c = m_window_height / 2.0f + ink_off;
            y1 = static_cast<int>(c - 0.3f * ink_h + 0.5f);
            y2 = static_cast<int>(c + 0.3f * ink_h + 0.5f);
        }
        else
        {
            const int row_h = m_window_height / rows_count;
            const int margin = DPI(sd.vertical_margin);
            const float c_first = (-margin + row_h - 1) / 2.0f;                                   // middle of the rect of the first row
            const float c_last = ((rows_count - 1) * row_h + m_window_height + margin) / 2.0f;    // middle of the rect of the last row
            y1 = static_cast<int>(c_first + ink_off + 0.5f);
            y2 = static_cast<int>(c_last + ink_off + 0.5f);
        }
        if (y2 <= y1)
            y2 = y1 + 1;
        draw.FillRect(CRect(x, y1, x + w, y2), sd.separator_color, static_cast<BYTE>(sd.separator_alpha * 255 / 100));
    };
'''),
])
replace_between(D, '            if (theApp.m_taskbar_data.horizontal_arrange) //水平排列\n', '        }\n        //任务栏在桌面两侧\n',
'''            const int rows = theApp.m_taskbar_data.RowsClamped();
            if (rows <= 1) //水平排列
            {
                if (index > 0)
                    item_rect.MoveToX(item_rect.right + ColumnGap());
                item_rect.right = item_rect.left + iter->item_width.TotalWidth();
                item_rect.bottom = item_rect.top + m_window_height;
                if (iter->IsPlugin())
                    DrawPluginItem(draw, iter->PluginItem(), item_rect, iter->item_width.label_width);
                else
                    DrawDisplayItem(draw, iter->ItemType(), item_rect, iter->item_width.label_width);
                if (index < item_count - 1)
                    draw_separator(item_rect.right, 1);
            }
            else if (index % rows == 0)     // [patch] a column of up to "rows" items is drawn when its first item is reached
            {
                const int n = min(rows, item_count - index);
                const int left = item_rect.right + (index == 0 ? DPI(theApp.m_taskbar_data.item_space) : ColumnGap());
                if (n < 2)      // the last single item uses the whole height (name above, value below)
                {
                    item_rect.MoveToXY(left, 0);
                    item_rect.bottom = m_window_height;
                    item_rect.right = item_rect.left + iter->item_width.MaxWidth();
                    if (iter->IsPlugin())
                        DrawPluginItem(draw, iter->PluginItem(), item_rect, iter->item_width.label_width, true);
                    else
                        DrawDisplayItem(draw, iter->ItemType(), item_rect, iter->item_width.label_width, true);
                }
                else
                {
                    const int width = ColumnWidth(m_item_widths, index, n);
                    const int row_h = m_window_height / rows;
                    const int margin = DPI(theApp.m_taskbar_data.vertical_margin);
                    for (int k = 0; k < n; ++k)
                    {
                        CRect rc;
                        rc.left = left;
                        rc.right = left + width;
                        rc.top = k * row_h;
                        rc.bottom = (k == rows - 1) ? m_window_height : (k + 1) * row_h - 1;
                        if (k == 0)
                            rc.top -= margin;
                        if (k == rows - 1)
                            rc.bottom += margin;
                        const auto& wi = m_item_widths[index + k];
                        if (wi.IsPlugin())
                            DrawPluginItem(draw, wi.PluginItem(), rc, wi.item_width.label_width);
                        else
                            DrawDisplayItem(draw, wi.ItemType(), rc, wi.item_width.label_width);
                    }
                    item_rect.left = left;
                    item_rect.right = left + width;
                    item_rect.top = 0;
                    item_rect.bottom = m_window_height;
                    if (index + n < item_count)
                        draw_separator(item_rect.right, rows);
                }
            }
''')


# column gap helper (before ShowInfo) and the number that the host draws for icon plugins (battery, bluetooth battery)
patch(D, [
    ('void CTaskBarDlg::ShowInfo(CDC* pDC)\n{\n',
     '''// [patch] space between two columns: the item space, or - when the column separator is shown - the gap on both
// sides of the separator plus the separator itself (the gap is measured from the content of the column)
static int ColumnGap()
{
    const auto& d = theApp.m_taskbar_data;
    if (d.separator_enable && d.separator_width > 0)
        return 2 * theApp.DPI(d.separator_gap) + theApp.DPI(d.separator_width);
    return theApp.DPI(d.item_space);
}

// [patch] height of the digits (ink) and where their middle is, relative to the middle of the line of text
static void TextInkMetrics(CDC* pDC, CFont* font, int& ink_h, float& ink_off)
{
    CFont* old_font = pDC->SelectObject(font);
    TEXTMETRIC tm{};
    pDC->GetTextMetrics(&tm);
    GLYPHMETRICS gm{};
    MAT2 mat{ {0, 1}, {0, 0}, {0, 0}, {0, 1} };
    if (::GetGlyphOutlineW(pDC->GetSafeHdc(), L'0', GGO_METRICS, &gm, 0, nullptr, &mat) != GDI_ERROR)
        ink_h = static_cast<int>(gm.gmBlackBoxY);
    else
        ink_h = tm.tmAscent * 7 / 10;
    ink_off = tm.tmAscent - ink_h / 2.0f - tm.tmHeight / 2.0f;
    pDC->SelectObject(old_font);
}

// [patch] the blank items of the Dummy plugin never make a column wider (only a column that has nothing else uses their width)
template<class Vec>
static int ColumnWidth(const Vec& items, int first, int count)
{
    int width = 0, blank_width = 0;
    bool normal = false;
    for (int k = 0; k < count; ++k)
    {
        const auto& wi = items[first + k];
        const bool blank = wi.IsPlugin() && wi.PluginItem() != nullptr && wi.PluginItem()->GetItemId() != nullptr
            && wcsncmp(wi.PluginItem()->GetItemId(), L"DummyBlank", 10) == 0;
        if (blank)
            blank_width = max(blank_width, wi.item_width.TotalWidth());
        else
        {
            width = max(width, wi.item_width.TotalWidth());
            normal = true;
        }
    }
    return normal ? width : blank_width;
}

// [patch] center of the text, from the top of the first row to the bottom of the last row (in the window), see Win11TaskbarDlg
float CTaskBarDlg::GetTextBlockCenter()
{
    int ink_h = 0;
    float ink_off = 0;
    CClientDC dc(this);
    TextInkMetrics(&dc, &m_font, ink_h, ink_off);
    float center = m_window_height / 2.0f;
    const int rows = theApp.m_taskbar_data.RowsClamped();
    if (rows >= 2 && IsTasksbarOnTopOrBottom())
    {
        const int row_h = m_window_height / rows;
        const int margin = DPI(theApp.m_taskbar_data.vertical_margin);
        const float c_first = (-margin + row_h - 1) / 2.0f;
        const float c_last = ((rows - 1) * row_h + m_window_height + margin) / 2.0f;
        center = (c_first + c_last) / 2.0f;
    }
    return center + ink_off;
}

void CTaskBarDlg::ShowInfo(CDC* pDC)
{
'''),
])
replace_between(D, '                std::wstring host_text(item->GetItemValueText() != nullptr ? item->GetItemValueText() : L"");\n',
                '                // one-shot request: the next DrawItem call of the plugin draws only the icon\n',
'''                std::wstring host_text(item->GetItemValueText() != nullptr ? item->GetItemValueText() : L"");
                std::wstring sample_text(item->GetItemValueSampleText() != nullptr ? item->GetItemValueSampleText() : L"");
                // [patch] A number with fewer digits than the sample ("100%" has 3) gets the fill character in front, like
                // every other item. The text box has the width of the sample, so the icons and numbers of the items above
                // each other always line up. The fill characters are drawn one by one and NOT as part of the text: a right-to-left
                // fill character (Arabic full stop) would be mirrored by the text layout ("80ˍ%").
                size_t sample_digits = 0, digits = 0;
                while (sample_digits < sample_text.size() && sample_text[sample_digits] >= L'0' && sample_text[sample_digits] <= L'9')
                    ++sample_digits;
                while (digits < host_text.size() && host_text[digits] >= L'0' && host_text[digits] <= L'9')
                    ++digits;
                const bool numeric_like = !host_text.empty() && (digits > 0 || host_text[0] == L'%');
                const std::wstring& pad = ValuePadChars();
                CFont* old_font = m_pDC->SelectObject(&m_font);
                int text_w = m_pDC->GetTextExtent(host_text.c_str(), static_cast<int>(host_text.size())).cx;
                int box_w = m_pDC->GetTextExtent(sample_text.c_str(), static_cast<int>(sample_text.size())).cx;
                int pad_w = pad.empty() ? 0 : m_pDC->GetTextExtent(pad.c_str(), static_cast<int>(pad.size())).cx;
                int digit_w = m_pDC->GetTextExtent(L"0", 1).cx;
                if (digit_w < 1)
                    digit_w = 1;
                m_pDC->SelectObject(old_font);
                if (text_w > box_w)
                    box_w = text_w;
                // icon + text box are one block, centered in the column
                int offset = (rect.Width() - (host_icon_w + box_w)) / 2;
                if (offset < 0)
                    offset = 0;
                int block_left = rect.left + offset;      // the code after this block needs it
                const int box_left = block_left + host_icon_w;
                CRect rect_text = rect;
                rect_text.left = box_left;
                if (numeric_like)
                {
                    rect_text.right = box_left + box_w;
                    drawer.DrawWindowText(ExpandV(rect_text), host_text.c_str(), value_text_color, IDrawCommon::Alignment::RIGHT);
                    const int text_left = box_left + box_w - text_w;
                    if (pad_w > 0 && digits < sample_digits)
                    {
                        // one fill character per missing digit (a cell as wide as a digit), never left of the box
                        const int cells = (text_left - box_left + digit_w / 2) / digit_w;
                        for (int i = 1; i <= cells; ++i)
                        {
                            CRect rect_cell = rect_text;
                            rect_cell.right = text_left - (i - 1) * digit_w;
                            rect_cell.left = rect_cell.right - digit_w;
                            if (rect_cell.left < box_left)
                                break;
                            drawer.DrawWindowText(ExpandV(rect_cell), pad.c_str(), value_text_color, IDrawCommon::Alignment::CENTER);
                        }
                    }
                }
                else
                {
                    rect_text.right = box_left + box_w + 8;
                    drawer.DrawWindowText(ExpandV(rect_text), host_text.c_str(), value_text_color, IDrawCommon::Alignment::LEFT);
                }
''')

# [patch] built-in items: one fill character per cell, never left of the number box; traffic sample wide enough
replace_between(D, '            int count = (space + pad_w / 4) / pad_w;\n',
                '        }\n    }\n}\n\nvoid CTaskBarDlg::DrawDisplayItem(IDrawCommon& drawer, DisplayItem type, CRect rect, int label_width, bool vertical)\n',
'''            // [patch] one fill character per missing digit: every cell is as wide as a digit and the fill character is
            // centered in it, so a digit that appears removes exactly one fill character and nothing shifts. The cells are
            // drawn one by one (not as one string: a right-to-left fill character such as the Arabic full stop would be mirrored
            // by the text layout) and never left of the number box (nothing spills over the colon).
            const int cells = (space + digit_w / 2) / digit_w;
            const int x_right = rect_value.left + num_width - number_w;
            for (int i = 1; i <= cells; ++i)
            {
                CRect rect_cell = rect_value;
                rect_cell.right = x_right - (i - 1) * digit_w;
                rect_cell.left = rect_cell.right - digit_w;
                if (rect_cell.left < rect_value.left)
                    break;
                drawer.DrawWindowText(ExpandV(rect_cell), pad.c_str(), color, IDrawCommon::Alignment::CENTER);
            }
''')
patch(TB + 'DisplayItem.cpp', [
    ('sample_str = _T("999.99 MB");', 'sample_str = _T("1023.99 MB");      // [patch] 1000 - 1023 MB has 4 digits (from 1024 MB on the unit is GB)'),
    ('sample_str = _T("999.99MB");', 'sample_str = _T("1023.99MB");'),
])

# CalculateWindowSize
patch(D, [
    ('    bool horizontal_arrange = theApp.m_taskbar_data.horizontal_arrange && m_taskbar_on_top_or_bottom;\n',
     '    const int tb_rows = theApp.m_taskbar_data.RowsClamped();\n    bool horizontal_arrange = (tb_rows <= 1) && m_taskbar_on_top_or_bottom;\n'),
    ('        if (theApp.m_taskbar_data.horizontal_arrange)   //水平排列时\n',
     '        if (tb_rows <= 1)   //水平排列时\n'),
    ('            m_window_width += DPI(theApp.m_taskbar_data.item_space) * item_count;   //加上每个标签间的空隙\n',
     '            m_window_width += (item_count > 0 ? ColumnGap() * (item_count - 1) + DPI(theApp.m_taskbar_data.item_space) : 0);   //加上每个标签间的空隙\n'),
    ('''        if (!horizontal_arrange)
            m_window_height = TASKBAR_WND_HEIGHT;
        else
            m_window_height = TASKBAR_WND_HEIGHT * 2 / 3;
''',
     '''        // [patch] fixed height for 1, 2 and 3 rows (46 px; never higher than the taskbar itself)
        m_window_height = DPI(46);
        if (m_rcTaskbar.Height() > 0 && m_rcTaskbar.Height() < m_window_height)
            m_window_height = m_rcTaskbar.Height();
        if (tb_rows >= 2)
        {
            // all rows get the same height: the row height is rounded UP (3 rows: 3 x 16 = 48 instead of 46 with 1 px left over),
            // but the window never gets higher than the taskbar
            int row_h = (m_window_height + tb_rows - 1) / tb_rows;
            if (m_rcTaskbar.Height() > 0 && row_h * tb_rows > m_rcTaskbar.Height())
                row_h = m_rcTaskbar.Height() / tb_rows;
            m_window_height = row_h * tb_rows;
        }
'''),
])
replace_between(D, '    // [patch] make the upper and lower item of the same column line up:\n', '    //计算窗口总宽度\n',
'''    // [patch] unit box = the widest unit text that was really shown so far (grows only; cleared when the settings change)
    {
        auto& high_water = UnitHighWater();
        for (auto& wi : m_item_widths)
        {
            ItemWidth& iw = wi.item_width;
            if (iw.num_width <= 0 || iw.value_width <= iw.num_width)
                continue;
            std::wstring text;
            std::wstring key;
            if (wi.IsPlugin())
            {
                if (wi.PluginItem() == nullptr)
                    continue;
                const wchar_t* plugin_text = wi.PluginItem()->GetItemValueText();
                text = (plugin_text != nullptr) ? plugin_text : L"";
                key = L"p:";
                key += wi.PluginItem()->GetItemId();
            }
            else
            {
                text = wi.GetItemValueText(false).GetString();
                key = L"i:" + std::to_wstring(static_cast<int>(wi.ItemType()));
            }
            size_t n = 0;
            while (n < text.size() && IsNumberChar(text[n]))
                ++n;
            if (n == 0)
                continue;       // no number (NaN, words): keep the sample based width
            size_t m = n;
            while (m < text.size() && (text[m] == L' ' || text[m] == 0x00A0))
                ++m;
            if (m >= text.size())
                continue;       // no unit
            int unit_w = m_pDC->GetTextExtent(text.c_str() + m, static_cast<int>(text.size() - m)).cx;
            int& best = high_water[key];
            if (unit_w > best)
                best = unit_w;
            iw.value_width = iw.num_width + best;
        }
    }

    // [patch] make the items of the same column (1 - 3 rows) line up:
    //  - items with a name : label box (name + gap + colon) equally wide -> colons and values start at the same x;
    //                        number box equally wide -> units start at the same x
    //  - no name, values with a unit: same format as with names (number right, unit left)
    //  - otherwise an item without a name is centered (see DrawSplitValue)
    if (m_taskbar_on_top_or_bottom && tb_rows >= 2)
    {
        for (int g = 0; g < item_count; g += tb_rows)
        {
            const int n = min(tb_rows, item_count - g);
            if (n < 2)
                break;
            int label_max = 0, num_max = 0, labeled_num = 0;
            for (int k = 0; k < n; ++k)
            {
                ItemWidth& w = m_item_widths[g + k].item_width;
                if (w.label_width > 0)
                {
                    label_max = max(label_max, w.label_width);
                    if (w.num_width > 0)
                    {
                        num_max = max(num_max, w.num_width);
                        ++labeled_num;
                    }
                }
            }
            for (int k = 0; k < n; ++k)
            {
                ItemWidth& w = m_item_widths[g + k].item_width;
                if (w.label_width > 0)
                    w.label_width = label_max;
                if (labeled_num >= 2 && w.label_width > 0 && w.num_width > 0)
                {
                    w.value_width += num_max - w.num_width;
                    w.num_width = num_max;
                }
            }
            int plain_max = 0, plain_count = 0;
            for (int k = 0; k < n; ++k)
            {
                ItemWidth& w = m_item_widths[g + k].item_width;
                if (w.label_width == 0 && w.num_width > 0 && w.value_width > w.num_width)
                {
                    plain_max = max(plain_max, w.num_width);
                    ++plain_count;
                }
            }
            if (plain_count >= 2)
            {
                for (int k = 0; k < n; ++k)
                {
                    ItemWidth& w = m_item_widths[g + k].item_width;
                    if (w.label_width == 0 && w.num_width > 0 && w.value_width > w.num_width)
                    {
                        w.value_width += plain_max - w.num_width;
                        w.num_width = plain_max;
                        w.align_units = true;
                    }
                }
            }
        }
    }

''')
replace_between(D, '        else        //非水平排列时，每两个一组排列\n', '    }\n    else        //任务栏在桌面两侧时\n',
'''        else        //非水平排列时，每 tb_rows 个一组排列
        {
            for (int g = 0; g < item_count; g += tb_rows)
            {
                const int n = min(tb_rows, item_count - g);
                if (n < 2)      //最后一个单独的项目使用整个高度
                {
                    m_window_width += m_item_widths[g].item_width.MaxWidth();
                }
                else
                {
                    m_window_width += ColumnWidth(m_item_widths, g, n);
                }
            }

            const int column_count = (item_count + tb_rows - 1) / tb_rows;
            m_window_width += DPI(theApp.m_taskbar_data.item_space) * 2 + ColumnGap() * (column_count > 0 ? column_count - 1 : 0);   //加上每个标签间的空隙
        }
''')

# ================================================================ Anoobis Monitor: name, no online functions
import re as _re

def patch_soft(path, edits):
    """Replaces every occurrence of the texts (cosmetic changes, never fails)."""
    text, bom, crlf = _read(path)
    for old, new in edits:
        text = text.replace(old, new)
    _write(path, text, bom, crlf)

def patch_regex_soft(path, edits):
    text, bom, crlf = _read(path)
    for pattern, repl in edits:
        text = _re.sub(pattern, repl, text)
    _write(path, text, bom, crlf)

def patch_utf16_regex_soft(path, edits):
    raw = open(path, 'rb').read()
    text = raw.decode('utf-16')
    crlf = '\r\n' in text
    text = text.replace('\r\n', '\n')
    for pattern, repl in edits:
        text = _re.sub(pattern, repl, text)
    if crlf:
        text = text.replace('\n', '\r\n')
    open(path, 'wb').write(b'\xff\xfe' + text.encode('utf-16-le'))

# 1. the product is called "Anoobis Monitor" (the exe file name, the window class and the copyright / license notices stay)
patch_utf16_regex_soft(TB + 'TrafficMonitor.rc', [
    (r'(VALUE "ProductName", )"TrafficMonitor"', r'\1"Anoobis Monitor"'),
    (r'(VALUE "FileDescription", )"Traffic Monitor"', r'\1"Anoobis Monitor"'),
    (r'CAPTION "TrafficMonitor"', 'CAPTION "Anoobis Monitor"'),
    # menu items that open web pages or check for updates
    (r'[ \t]*MENUITEM "TXT_(HELP|FAQ|UPDATE_LOG|CHECK_UPDATE)",[ \t]+ID_\w+\n', ''),
])
patch_soft(TB + 'language/English.ini', [('TrafficMonitor', 'Anoobis Monitor')])
patch(TB + 'language/English.ini', [
    ('TXT_ABOUT_COPYRIGHT = "Copyright (C) <%1%> By ZhongYang\\nLast compiled date: <%2%>"',
     'TXT_ABOUT_COPYRIGHT = "Based on TrafficMonitor, Copyright (C) <%1%> By ZhongYang\\nLast compiled date: <%2%>"'),
])

# 2. no online update check, no links to web pages
patch_soft(TB + 'LinkStatic.cpp', [('ShellExecute(NULL, _T("open"), m_strURL, NULL, NULL, SW_SHOW);', '(void)0;      // [patch] links to web pages are removed')])
patch_soft(TB + 'TrafficMonitor.cpp', [
    ('AfxBeginThread(CheckUpdateThreadFunc, (LPVOID)message);', '(void)message;      // [patch] no online update check'),
    ('ShellExecute(NULL, _T("open"), help_url, NULL, NULL, SW_SHOW);', '(void)help_url;      // [patch] no web pages'),
    ('ShellExecute(NULL, _T("open"), url, NULL, NULL, SW_SHOW);', '(void)url;      // [patch] no web pages'),
    ('ShellExecute(NULL, _T("open"), link.c_str(), NULL, NULL, SW_SHOW);', '(void)link;      // [patch] no web pages'),
])
patch_regex_soft(TB + 'GeneralSettingsDlg.cpp', [
    (r'(    \(\(CButton\*\)GetDlgItem\(IDC_CHECK_UPDATE_CHECK\)\)->SetCheck\(m_data\.check_update_when_start\);\n)',
     r'\1    // [patch] no online update check: hide everything that belongs to it\n'
     r'    for (UINT id : { IDC_CHECK_UPDATE_CHECK, IDC_CHECK_NOW_BUTTON, IDC_UPDATE_SORUCE_STATIC, IDC_GITHUB_RADIO, IDC_GITEE_RADIO })\n'
     r'        if (GetDlgItem(id) != nullptr)\n            GetDlgItem(id)->ShowWindow(SW_HIDE);\n'),
])
patch_regex_soft(TB + 'PluginManagerDlg.cpp', [
    (r'(    m_plugin_dev_guide_lnk\.SetURL\([^\n]*\);\n)',
     r'\1    m_plugin_download_lnk.ShowWindow(SW_HIDE);      // [patch] links to web pages are removed\n    m_plugin_dev_guide_lnk.ShowWindow(SW_HIDE);\n'),
])
patch_regex_soft(TB + 'SkinDlg.cpp', [
    (r'(    m_skin_course\.SetURL\([^\n]*\);\n)',
     r'\1    m_skin_course.ShowWindow(SW_HIDE);      // [patch] links to web pages are removed\n    m_skin_download.ShowWindow(SW_HIDE);\n'),
])
patch_regex_soft(TB + 'AboutDlg.cpp', [
    (r'(    m_gitee\.SetURL\([^\n]*\);\n)',
     r'\1    m_mail.ShowWindow(SW_HIDE);      // [patch] links to web pages are removed\n    m_github.ShowWindow(SW_HIDE);\n    m_gitee.ShowWindow(SW_HIDE);\n'),
])

# ================================================================ vertical position and blank items
patch(D.replace('TaskBarDlg.cpp', 'TaskBarDlg.h'), [
    ('    void CalculateWindowSize();', '    float GetTextBlockCenter();        // [patch] center of the text block (first row top .. last row bottom) in the window\n    void CalculateWindowSize();'),
])
patch(TB + 'Win11TaskbarDlg.cpp', [
    ('        m_rect.MoveToY((m_rcStart.Height() - m_rect.Height()) / 2 + (m_rcTaskbar.Height() - m_rcStart.Height()) + DPI(theApp.m_taskbar_data.window_offset_top));',
     '        // [patch] the text block (from the top of the first row to the bottom of the last row) is centered in the WHOLE height of the taskbar\n'
     '        m_rect.MoveToY(static_cast<int>(m_rcTaskbar.Height() / 2.0f - GetTextBlockCenter() + 0.5f) + DPI(theApp.m_taskbar_data.window_offset_top));'),
])
patch(D, [
    ('        drawer.SetTextColor(value_text_color);\n        // [patch] custom drawn item (icon + text, indicators, ...)\n',
     '''        // [patch] blank item (DummyBlank01.. of the Dummy plugin): the text that is set for the item in the display settings, in the
        // color of the item name, centered in the width of its column. Text that is too long is cut: it never makes the column wider.
        if (item->GetItemId() != nullptr && wcsncmp(item->GetItemId(), L"DummyBlank", 10) == 0)
        {
            const std::wstring blank_text = theApp.m_taskbar_data.disp_str.GetConst(item);
            if (!blank_text.empty())
                drawer.DrawWindowText(ExpandV(rect), blank_text.c_str(), label_text_color, IDrawCommon::Alignment::CENTER);
            return;
        }
        drawer.SetTextColor(value_text_color);
        // [patch] custom drawn item (icon + text, indicators, ...)
'''),
])

print('stage 2 patches applied')
