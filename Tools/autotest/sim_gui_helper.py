import wx
import os
import sys

class SimVehicleGUI(wx.App):
    def __init__(self, opts, vinfo, vehicle_map):
        self.opts = opts
        self.vinfo = vinfo
        self.vehicle_map = vehicle_map
        self.launch = False
        # Initialize the wx.App
        super().__init__()

    def show_and_run(self):
        frame = GUIFrame(None, "ArduPilot SITL GUI Launcher", self.opts, self.vinfo, self.vehicle_map)
        frame.Centre()
        frame.Show()
        self.MainLoop()
        return self.launch

class GUIFrame(wx.Frame):
    def __init__(self, parent, title, opts, vinfo, vehicle_map):
        super().__init__(parent, title=title, size=(450, 600))
        self.opts = opts
        self.vinfo = vinfo
        self.vehicle_map = vehicle_map
        
        panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # --- Header ---
        header_text = wx.StaticText(panel, label="SITL Simulation Setup")
        header_font = header_text.GetFont()
        header_font.SetPointSize(14)
        header_font.SetWeight(wx.FONTWEIGHT_BOLD)
        header_text.SetFont(header_font)
        main_sizer.Add(header_text, 0, wx.ALL | wx.ALIGN_CENTER_HORIZONTAL, 15)

        # --- Vehicle Selection ---
        main_sizer.Add(wx.StaticText(panel, label="Vehicle Type:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 15)
        
        # 1. Logic to detect vehicle from current directory
        curr_dir = os.path.basename(os.getcwd())
        detected_vehicle = None
        if curr_dir in vehicle_map:
            detected_vehicle = vehicle_map[curr_dir]
        elif curr_dir.lower() in vehicle_map:
            detected_vehicle = vehicle_map[curr_dir.lower()]

        # 2. Define the strict display list you requested
        display_names = ["ArduCopter", "AntennaTracker", "ArduPlane", "ArduSub", "Blimp", "Rover", "Helicopter"]
        
        # Mapping for Helicopter (usually part of ArduCopter build)
        internal_map = {"Helicopter": "ArduCopter"}

        status_label = "Choose vehicle type"
        status_color = wx.Colour(100, 100, 100)
        is_locked = False

        # 3. Apply locking logic
        # If in a vehicle dir, or if --gui was used in a vehicle dir
        if detected_vehicle:
            # Match the detected internal name back to our display list
            # e.g., if detected 'ArduCopter', show 'ArduCopter'
            current_choice = [detected_vehicle]
            status_label = f"Locked to {detected_vehicle} (Current Directory)"
            status_color = wx.Colour(200, 0, 0)
            is_locked = True
        else:
            current_choice = display_names

        self.vehicle_cb = wx.ComboBox(panel, choices=current_choice, style=wx.CB_READONLY)
        self.vehicle_cb.SetSelection(0)
        
        if is_locked:
            self.vehicle_cb.Disable()

        main_sizer.Add(self.vehicle_cb, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 15)
        
        self.status_text = wx.StaticText(panel, label=status_label)
        self.status_text.SetForegroundColour(status_color)
        main_sizer.Add(self.status_text, 0, wx.LEFT | wx.RIGHT | wx.TOP, 15)

        # --- Aircraft Scenario (--aircraft) ---
        main_sizer.Add(wx.StaticLine(panel), 0, wx.EXPAND | wx.ALL, 15)
        main_sizer.Add(wx.StaticText(panel, label="Aircraft / Scenario Name:"), 0, wx.LEFT, 15)

        self.aircraft_txt = wx.TextCtrl(panel, value=opts.aircraft if opts.aircraft else "")
        self.aircraft_txt.SetHint("e.g. MyCustomCopter")
        main_sizer.Add(self.aircraft_txt, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 15)

       # Cleaner help text
        aircraft_help = wx.StaticText(panel, label="Uses configuration from the autotest aircrafts directory.")
        aircraft_help.SetForegroundColour((100, 100, 100)) # Slightly darker for better readability
        aircraft_help.SetFont(wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_ITALIC, wx.FONTWEIGHT_NORMAL))
        main_sizer.Add(aircraft_help, 0, wx.LEFT | wx.BOTTOM, 15)
        # --- Instance Settings ---
        hbox = wx.BoxSizer(wx.HORIZONTAL)
        hbox.Add(wx.StaticText(panel, label="Number of Vehicles :"), 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 15)
        self.instance_spc = wx.SpinCtrl(panel, value=str(getattr(opts, 'count', 1)), min=1, max=20)
        hbox.Add(self.instance_spc, 0, wx.LEFT, 10)
        main_sizer.Add(hbox, 0, wx.EXPAND | wx.TOP, 10)

        # --- MAVProxy Options ---
        main_sizer.Add(wx.StaticLine(panel), 0, wx.EXPAND | wx.ALL, 15)
        main_sizer.Add(wx.StaticText(panel, label="MAVProxy Modules:"), 0, wx.LEFT, 15)
        
        self.map_chk = wx.CheckBox(panel, label="Enable Map (--map)")
        self.console_chk = wx.CheckBox(panel, label="Enable Console (--console)")
        
        self.map_chk.SetValue(opts.map)
        self.console_chk.SetValue(opts.console)
        
        main_sizer.Add(self.map_chk, 0, wx.LEFT | wx.TOP, 15)
        main_sizer.Add(self.console_chk, 0, wx.LEFT | wx.TOP, 10)

        # --- Launch Button ---
        main_sizer.AddStretchSpacer()
        self.launch_btn = wx.Button(panel, label="START SIMULATION", size=(-1, 60))
        self.launch_btn.SetBackgroundColour(wx.Colour(34, 139, 34)) 
        self.launch_btn.SetForegroundColour(wx.WHITE)
        
        btn_font = self.launch_btn.GetFont()
        btn_font.SetWeight(wx.FONTWEIGHT_BOLD)
        btn_font.SetPointSize(12)
        self.launch_btn.SetFont(btn_font)
        
        self.launch_btn.Bind(wx.EVT_BUTTON, self.on_launch)
        main_sizer.Add(self.launch_btn, 0, wx.EXPAND | wx.ALL, 20)

        panel.SetSizer(main_sizer)
        self.Layout()

    def on_launch(self, event):
        # Determine internal vehicle name
        choice = self.vehicle_cb.GetValue()
        # Handle the Helicopter -> ArduCopter mapping
        if choice == "Helicopter":
            self.opts.vehicle = "ArduCopter"
        else:
            self.opts.vehicle = choice

        self.opts.count = self.instance_spc.GetValue()
        self.opts.map = self.map_chk.GetValue()
        self.opts.console = self.console_chk.GetValue()
        
        # Handle Aircraft Scenario
        val = self.aircraft_txt.GetValue().strip()
        self.opts.aircraft = val if val else None
        
        # Signal success and close
        wx.GetApp().launch = True
        self.Close()