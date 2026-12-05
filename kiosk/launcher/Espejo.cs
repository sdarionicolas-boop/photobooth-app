// Panel del evento: one window to name the event, start/stop the mirror, take pictures, find the photos and print again.
// Built with the C# compiler that ships with Windows (see kiosk/build-launcher.ps1), so no extra tools are needed.
using System;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Printing;
using System.IO;
using System.Linq;
using System.Net;
using System.Windows.Forms;

class Espejo : Form
{
    static readonly string Root = FindRoot();
    static readonly string Pointer = Path.Combine(Root, "media", "evento_actual.txt"); // written by the app: the folder of the running event
    static readonly string LastEvent = Path.Combine(Root, "media", "ultimo_evento.txt");
    static readonly string BaseFolder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "Fotos Espejo");

    TextBox phrase = new TextBox();
    TextBox date = new TextBox();
    ComboBox design = new ComboBox();
    ComboBox printer = new ComboBox();
    TextBox maxSheets = new TextBox();
    static readonly string[] DesignIds = { "noche", "oro", "blanco", "rosa", "esmeralda", "fiesta" };
    static readonly string[] DesignNames = { "Noche estrellada", "Negro y oro", "Blanco elegante", "Rosa romantico", "Verde esmeralda", "Fiesta de colores" };
    Label status = new Label();
    Label info = new Label();
    Timer timer = new Timer();

    static string FindRoot()
    {
        var dir = new DirectoryInfo(AppDomain.CurrentDomain.BaseDirectory);
        while (dir != null && !Directory.Exists(Path.Combine(dir.FullName, "kiosk"))) dir = dir.Parent;
        return dir != null ? dir.FullName : AppDomain.CurrentDomain.BaseDirectory;
    }

    // folder of the event in use (made by the app), or the folder that holds all events
    static string EventFolder()
    {
        try
        {
            if (File.Exists(Pointer))
            {
                var f = File.ReadAllText(Pointer).Trim();
                if (Directory.Exists(f)) return f;
            }
        }
        catch { }
        return BaseFolder;
    }

    Espejo()
    {
        Text = "Espejo magico - Panel del evento";
        ClientSize = new Size(460, 880);
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        Font = new Font("Segoe UI", 11f);
        BackColor = Color.FromArgb(20, 20, 30);
        ForeColor = Color.White;

        status.SetBounds(20, 12, 420, 28);
        status.Font = new Font("Segoe UI", 13f, FontStyle.Bold);
        Controls.Add(status);

        AddLabel("Frase del evento (ej: MIS XV LUCIA)", 46);
        phrase.SetBounds(20, 70, 420, 30);
        Controls.Add(phrase);
        AddLabel("Fecha (ej: 5/12/26)", 106);
        date.SetBounds(20, 130, 420, 30);
        Controls.Add(date);

        // last phrase used; the date proposed is today's
        try
        {
            if (File.Exists(LastEvent)) phrase.Text = File.ReadAllLines(LastEvent)[0];
        }
        catch { }
        date.Text = DateTime.Now.ToString("d/M/yy");

        AddLabel("Diseno del marco", 166);
        design.SetBounds(20, 190, 420, 30);
        design.DropDownStyle = ComboBoxStyle.DropDownList;
        design.Items.AddRange(DesignNames);
        design.SelectedIndex = 0;
        try
        {
            if (File.Exists(LastEvent))
            {
                var lines = File.ReadAllLines(LastEvent);
                if (lines.Length > 2) { int i = Array.IndexOf(DesignIds, lines[2]); if (i >= 0) design.SelectedIndex = i; }
            }
        }
        catch { }
        Controls.Add(design);

        AddLabel("Impresora", 226);
        printer.SetBounds(20, 250, 420, 30);
        printer.DropDownStyle = ComboBoxStyle.DropDownList;
        printer.Items.Add("(predeterminada de Windows)");
        foreach (string name in PrinterSettings.InstalledPrinters) printer.Items.Add(name);
        printer.SelectedIndex = 0;
        Controls.Add(printer);

        AddLabel("Tope de hojas a imprimir (0 = sin tope)", 286);
        maxSheets.SetBounds(20, 310, 420, 30);
        maxSheets.Text = "0";
        Controls.Add(maxSheets);

        try
        {
            if (File.Exists(LastEvent))
            {
                var lines = File.ReadAllLines(LastEvent);
                if (lines.Length > 3) { int i = printer.Items.IndexOf(lines[3]); if (i >= 0) printer.SelectedIndex = i; }
                if (lines.Length > 4) maxSheets.Text = lines[4];
            }
        }
        catch { }

        AddButton(0, "Iniciar espejo", Color.FromArgb(46, 125, 50), StartMirror);
        AddButton(1, "SACAR FOTO   (tecla F en la pantalla)", Color.FromArgb(160, 110, 20), delegate { TakePhoto("image/0"); });
        AddButton(2, "SACAR TIRA   (tecla T en la pantalla)", Color.FromArgb(160, 110, 20), delegate { TakePhoto("collage/1"); });
        AddButton(3, "Abrir carpeta del evento", Color.FromArgb(60, 60, 90), delegate { Open(EventFolder()); });
        AddButton(4, "Imprimir fotos otra vez...", Color.FromArgb(60, 60, 90), PrintAgain);
        AddButton(5, "Administracion (frase del evento)", Color.FromArgb(60, 60, 90), delegate { Process.Start("http://127.0.0.1:8000/#/setup"); });
        AddButton(6, "Cerrar espejo", Color.FromArgb(150, 50, 50), StopMirror);

        info.SetBounds(20, 820, 420, 56);
        info.Font = new Font("Segoe UI", 9f);
        info.ForeColor = Color.Silver;
        Controls.Add(info);

        timer.Interval = 5000;
        timer.Tick += delegate { RefreshState(); };
        timer.Start();
        RefreshState();
    }

    void AddLabel(string text, int y)
    {
        var l = new Label();
        l.Text = text;
        l.Font = new Font("Segoe UI", 9f);
        l.ForeColor = Color.Silver;
        l.SetBounds(20, y, 420, 20);
        Controls.Add(l);
    }

    void AddButton(int row, string text, Color color, EventHandler click)
    {
        var b = new Button();
        b.Text = text;
        b.SetBounds(20, 356 + row * 63, 420, 54);
        b.FlatStyle = FlatStyle.Flat;
        b.FlatAppearance.BorderSize = 0;
        b.BackColor = color;
        b.ForeColor = Color.White;
        b.Click += click;
        Controls.Add(b);
    }

    static bool IsUp()
    {
        try
        {
            var r = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8000/");
            r.Timeout = 1500;
            using (var resp = (HttpWebResponse)r.GetResponse()) return resp.StatusCode == HttpStatusCode.OK;
        }
        catch { return false; }
    }

    static int Count(string dir)
    {
        return Directory.Exists(dir) ? Directory.GetFiles(dir, "*.jpg").Length : 0;
    }

    void RefreshState()
    {
        bool up = IsUp();
        status.Text = up ? "Espejo funcionando" : "Espejo apagado";
        status.ForeColor = up ? Color.LightGreen : Color.Orange;
        var folder = EventFolder();
        info.Text = "Fotos con marco: " + Count(Path.Combine(folder, "Con marco")) + PrintInfo() + "\nCarpeta del evento: " + folder;
    }

    // "Hojas impresas: 12 de 40" from the app (only while it runs)
    static string PrintInfo()
    {
        try
        {
            var r = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8000/api/print/status");
            r.Timeout = 1500;
            using (var resp = r.GetResponse())
            using (var reader = new StreamReader(resp.GetResponseStream()))
            {
                var json = reader.ReadToEnd();
                var printed = JsonNumber(json, "sheets_printed");
                var max = JsonNumber(json, "max_sheets");
                return "   |   Hojas impresas: " + printed + (max != "0" ? " de " + max : "");
            }
        }
        catch { return ""; }
    }

    static string JsonNumber(string json, string key)
    {
        var i = json.IndexOf("\"" + key + "\":");
        if (i < 0) return "0";
        i += key.Length + 3;
        var j = i;
        while (j < json.Length && (char.IsDigit(json[j]) || json[j] == ' ')) j++;
        return json.Substring(i, j - i).Trim();
    }

    static void Open(string dir)
    {
        Directory.CreateDirectory(dir);
        Process.Start("explorer.exe", "\"" + dir + "\"");
    }

    void StartMirror(object s, EventArgs e)
    {
        var title = phrase.Text.Trim().Replace("\"", "");
        var day = date.Text.Trim().Replace("\"", "");
        if (title.Length == 0)
        {
            MessageBox.Show("Escribi la frase del evento (por ejemplo MIS XV LUCIA) antes de iniciar.");
            return;
        }
        if (day.Length == 0)
        {
            MessageBox.Show("Escribi la fecha del evento (por ejemplo 5/12/26).");
            return;
        }
        int sheets;
        if (!int.TryParse(maxSheets.Text.Trim(), out sheets) || sheets < 0)
        {
            MessageBox.Show("El tope de hojas tiene que ser un numero (0 = sin tope).");
            return;
        }
        var printerName = printer.SelectedIndex <= 0 ? "" : printer.SelectedItem.ToString().Replace("\"", "");
        if (IsUp())
        {
            MessageBox.Show("El espejo ya esta funcionando. Para cambiar la frase o la fecha, usa 'Administracion' o cerralo y volve a iniciarlo.");
            return;
        }
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(LastEvent));
            File.WriteAllLines(LastEvent, new[] { title, day, DesignIds[design.SelectedIndex], printerName, sheets.ToString() });
        }
        catch { }

        var psi = new ProcessStartInfo("powershell.exe",
            "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"" + Path.Combine(Root, "kiosk", "start-kiosk.ps1") + "\""
            + " -Title \"" + title + "\" -EventDate \"" + day + "\" -Design \"" + DesignIds[design.SelectedIndex] + "\" -Printer \"" + printerName + "\" -MaxSheets " + sheets);
        psi.WorkingDirectory = Root;
        psi.CreateNoWindow = true;
        psi.UseShellExecute = false;
        Process.Start(psi);
        status.Text = "Iniciando (puede tardar un minuto)...";
    }

    void StopMirror(object s, EventArgs e)
    {
        if (MessageBox.Show("Cerrar el espejo? Las fotos ya hechas quedan guardadas.", "Cerrar", MessageBoxButtons.YesNo) != DialogResult.Yes) return;
        // closes only the kiosk browser (own profile) and the photobooth server; nothing else
        var kill = new ProcessStartInfo("powershell.exe",
            "-NoProfile -Command \"Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'msedge.exe' -and $_.CommandLine -like '*photobooth-kiosk-profile*') -or ($_.Name -like 'python*' -and $_.CommandLine -like '*photobooth*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }\"");
        kill.CreateNoWindow = true;
        kill.UseShellExecute = false;
        Process.Start(kill);
    }

    // starts a capture on the running booth (same thing as the F / T keys on the screen)
    void TakePhoto(string action)
    {
        try
        {
            var r = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8000/api/actions/" + action);
            r.Timeout = 5000;
            using (r.GetResponse()) { }
        }
        catch (Exception ex) { MessageBox.Show("No se pudo sacar la foto. Esta iniciado el espejo? " + ex.Message); }
    }

    void PrintAgain(object s, EventArgs e)
    {
        var framed = Path.Combine(EventFolder(), "Con marco");
        var dlg = new OpenFileDialog();
        dlg.InitialDirectory = Directory.Exists(framed) ? framed : EventFolder();
        dlg.Filter = "Fotos (*.jpg)|*.jpg";
        dlg.Multiselect = true;
        dlg.Title = "Elegi las fotos a imprimir (ordena por fecha para ver las ultimas)";
        if (dlg.ShowDialog() != DialogResult.OK) return;
        foreach (var f in dlg.FileNames) SendToPrinter(f, false);
    }

    // the app prints it (10x15 sheet), counts it and writes it in Impresiones.csv; it asks before printing a photo twice
    void SendToPrinter(string file, bool force)
    {
        var body = "{\"path\": \"" + file.Replace("\\", "\\\\") + "\", \"copies\": 1, \"force\": " + (force ? "true" : "false") + "}";
        try
        {
            var r = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8000/api/print/file");
            r.Method = "POST";
            r.ContentType = "application/json";
            r.Timeout = 8000;
            var bytes = System.Text.Encoding.UTF8.GetBytes(body);
            using (var stream = r.GetRequestStream()) stream.Write(bytes, 0, bytes.Length);
            using (r.GetResponse()) { }
        }
        catch (WebException ex)
        {
            var response = ex.Response as HttpWebResponse;
            if (response != null && (int)response.StatusCode == 409 && !force)
            {
                string text;
                using (var reader = new StreamReader(response.GetResponseStream())) text = reader.ReadToEnd();
                var m = System.Text.RegularExpressions.Regex.Match(text, "\"message\":\\s*\"([^\"]*)\"");
                var msg = m.Success ? m.Groups[1].Value : "Ya se imprimio o se alcanzo el tope.";
                if (MessageBox.Show(msg + "\n\nImprimir igual?", "Confirmar", MessageBoxButtons.YesNo) == DialogResult.Yes) SendToPrinter(file, true);
                return;
            }
            MessageBox.Show("No se pudo imprimir " + Path.GetFileName(file) + ". Esta iniciado el espejo? " + ex.Message);
        }
    }

    [STAThread]
    static void Main()
    {
        Application.EnableVisualStyles();
        Application.Run(new Espejo());
    }
}
