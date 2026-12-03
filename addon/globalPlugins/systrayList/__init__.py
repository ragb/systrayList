# -*- coding: utf-8 -*-
# List of SysTray elements - Global Plugin for NVDA
# Authors:
# Rui Fontes <rui.fontes@tiflotecnia.com>
# Rui Batista <ruiandrebatista@gmail.com>
# Masamitsu Misono <misono@nvsupport.org>
# Joseph Lee <joseph.lee22590@gmail.com>
# Shortcut: NVDA+f11
# Copyright 2013-2026, released under GPL.

import wx
import globalPluginHandler
import globalVars
import scriptHandler
from scriptHandler import script
import NVDAObjects
import winUser
import windowUtils

# from UIAHandler import handler
# import comtypes
import ctypes
from comtypes import COMError
import gui
import addonHandler

addonHandler.initTranslation()


def mouseEvents(location, *events):
	x, y = int(location[0] + location[2] / 2), int(location[1] + location[3] / 2)
	# move the cursor
	winUser.setCursorPos(x, y)
	# simulation of pressing mouse button
	for event in events:
		winUser.mouse_event(event, 0, 0, 0, 0)


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	def __init__(self):
		super(GlobalPlugin, self).__init__()
		# The dialog instance is initially None.
		# We only create it the first time the script is called.
		self._systrayListDialog = None

	def terminate(self):
		# Destroy the window on plugin deletion just to make sure it goes away
		# (to prevent strange things when reloading plugin)
		try:
			if self._systrayListDialog:
				self._systrayListDialog.Destroy()
		except (AttributeError, RuntimeError):
			pass

	def _findAccessibleLeafsFromWindowClassPath(self, windowClassPath):
		# Create a list of (obj.name, obj.location)
		h, FindWindowEx = 0, winUser.user32.FindWindowExW
		for element in windowClassPath:
			h = FindWindowEx(h, 0, element, 0)
		leafs = []
		o = NVDAObjects.IAccessible.getNVDAObjectFromEvent(h, -4, 1)
		# When o.next is None it means that there is no more objects on the systray.
		while o is not None:
			if o.name:
				leafs.append((o.name, o.location))
			o = o.next
		return leafs

	def _findAccessibleLeafsFromWindowClassPath11(self, windowClassPath):
		# Create a list of (obj.name, obj.location)
		h = 0
		for className in windowClassPath:
			h = ctypes.windll.user32.FindWindowExA(h, 0, className, 0)
			# if not h:
			# break
		obj = NVDAObjects.IAccessible.getNVDAObjectFromEvent(h, -4, 0).firstChild.children
		leafs = []
		for o in obj:
			leafs.append((o.name, o.location))
		return leafs

	def _findTaskbarUIALeafs(self, classNamePrefix):
		"""
		Create a list of (obj.name, obj.location) for the UIA elements on the taskbar
		whose class name starts with classNamePrefix.
		Since Windows 11 26H2 the taskbar buttons and the system tray buttons share
		a single container, so they can only be told apart by their class names
		(Taskbar.TaskListButtonAutomationPeer and SystemTray.*).
		"""
		import UIAHandler

		if not UIAHandler.handler:
			return []
		h = winUser.FindWindow("Shell_TrayWnd", None)
		if not h:
			return []
		client = UIAHandler.handler.clientObject
		TreeScope_Descendants = 4
		try:
			elements = client.ElementFromHandle(h).FindAll(
				TreeScope_Descendants,
				client.CreateTrueCondition(),
			)
		except COMError:
			return []
		leafs = []
		for i in range(elements.Length if elements else 0):
			element = elements.GetElement(i)
			try:
				if not (element.CurrentClassName or "").startswith(classNamePrefix):
					continue
				name = element.CurrentName or ""
				rect = element.CurrentBoundingRectangle
			except COMError:
				continue
			# Some names span several lines (e.g. network status); show them on one line.
			name = ", ".join(line.strip() for line in name.splitlines() if line.strip())
			if not name:
				continue
			leafs.append((name, (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)))
		return leafs

	def _findAccessibleLeafsFromWindowClassPath11_22h2(self):
		"""
		Create a list of (obj.name, obj.location)
		"""
		# Starting to find the handle of the Shell_TrayWnd window
		h = winUser.FindWindow("Shell_TrayWnd", None)
		# Now, lets get the handle of Windows.UI.Input.InputSite.WindowClass window, where the icons reside...
		hwnd = windowUtils.findDescendantWindow(
			h,
			visible=None,
			controlID=None,
			className="Windows.UI.Input.InputSite.WindowClass",
		)
		# Now, lets get all objects in this window and its location
		obj = NVDAObjects.IAccessible.getNVDAObjectFromEvent(hwnd, -4, 0).children
		leafs = []
		# We start in the second object because the first object do not interesse us...
		o = 1
		while o in range(len(obj)):
			leafs.append((obj[o].name.strip(), obj[o].location))
			o = o + 1
		return leafs

	@script(
		# Translators: Message to be announced during Keyboard Help
		description=_(
			"Shows the list of buttons on the System Tray. If pressed twice quickly, shows the items on the taskbar.",
		),
		# Translators: Name of the section in "Input gestures" dialog.
		category=_("Systray list"),
		gesture="kb:NVDA+f11",
	)
	def script_createList(self, gesture):
		if scriptHandler.getLastScriptRepeatCount() == 0:
			self._createSystrayList()
		else:
			self._createTaskList()

	def _createSystrayList(self):
		path = ("shell_TrayWnd", "TrayNotifyWnd", "SysPager", "ToolbarWindow32")
		path11 = ("shell_TrayWnd", "TrayNotifyWnd", "Windows.UI.Composition.DesktopWindowContentBridge")
		try:
			from winVersion import getWinVer, WinVersion

			win11_22h2 = getWinVer() >= WinVersion(major=10, minor=0, build=22621)
			win11 = getWinVer() >= WinVersion(major=10, minor=0, build=22000)
		except ImportError:
			win11_22h2 = win11 = False
		if win11_22h2:
			objects = self._findTaskbarUIALeafs("SystemTray.")
			if not objects:
				objects = self._findAccessibleLeafsFromWindowClassPath11_22h2()
		elif win11:
			objects = self._findAccessibleLeafsFromWindowClassPath11(path11)
		else:
			objects = self._findAccessibleLeafsFromWindowClassPath(path)
		self._createObjectsWindow(objects, _("System Tray List"), _("Icons on the System Tray:"))

	def _createTaskList(self):
		from winVersion import getWinVer, WinVersion

		win11_25h2 = getWinVer() >= WinVersion(major=10, minor=0, build=26200)
		if win11_25h2:
			objects = self._findTaskbarUIALeafs("Taskbar.TaskListButtonAutomationPeer")
			if not objects:
				objects = self._findAccessibleTaskbarLeafs_win11_25H2()
		else:
			objects = self._findAccessibleLeafsFromWindowClassPath(
				("Shell_TrayWnd", "RebarWindow32", "MSTaskSwWClass", "MSTaskListWClass"),
			)
		self._createObjectsWindow(
			objects,
			_("Taskbar List"),
			_("Icons of running applications on the taskbar:"),
		)

	def _findAccessibleTaskbarLeafs_win11_25H2(self):
		"""
		Create a list of (obj.name, obj.location)
		"""
		# Starting to find the handle of the Shell_TrayWnd window
		h = winUser.FindWindow("Shell_TrayWnd", None)
		# Now, lets get the handle of Windows.UI.Input.InputSite.WindowClass window, where the icons reside...
		hwnd = windowUtils.findDescendantWindow(
			h,
			visible=None,
			controlID=None,
			className="Windows.UI.Input.InputSite.WindowClass",
		)
		# Now, lets get all objects in this window and its location
		obj = NVDAObjects.IAccessible.getNVDAObjectFromEvent(hwnd, -4, 0).children
		taskbar = obj[0].children  # The obj[0] is a list of taskbar buttons + start button in first place
		leafs = []
		# We start in the second object because the first object do not interesse us...
		o = 1
		while o in range(len(taskbar)):
			leafs.append((taskbar[o].name, taskbar[o].location))
			o = o + 1
		return leafs

	def _createObjectsWindow(self, objects, title, label):
		if globalVars.appArgs.secure:
			return
		# If this is the first call create the Window
		if not self._systrayListDialog:
			self._systrayListDialog = SystrayListDialog(gui.mainFrame, objects)
		# Update the list in the dialog
		self._systrayListDialog.updateSystray(objects, title, label)
		# Show the window if it is hidden
		if not self._systrayListDialog.IsShown():
			gui.mainFrame.prePopup()
			self._systrayListDialog.Show()
			gui.mainFrame.postPopup()


class SystrayListDialog(wx.Dialog):
	def __init__(self, parent, systray, title=""):
		self.systray = systray
		super(SystrayListDialog, self).__init__(parent, title=title)
		# Create interface
		mainSizer = wx.BoxSizer(wx.VERTICAL)
		tasksSizer = wx.BoxSizer(wx.VERTICAL)
		# Create a label and a list view for systray entries
		# Label is above the list view.
		self.tasksLabel = wx.StaticText(self, -1)
		tasksSizer.Add(self.tasksLabel)
		self.listBox = wx.ListBox(self, wx.NewIdRef(), style=wx.LB_SINGLE, size=(550, 250))
		tasksSizer.Add(self.listBox, proportion=8)
		mainSizer.Add(tasksSizer)
		# Create buttons.
		# Buttons are in a horizontal row
		buttonsSizer = wx.BoxSizer(wx.HORIZONTAL)
		leftClickButtonID = wx.NewIdRef()
		# Translators: A button on the system tray list dialog to perform left mouse click.
		leftClickButton = wx.Button(self, leftClickButtonID, _("&Left Click"))
		buttonsSizer.Add(leftClickButton)
		leftDoubleClickButtonID = wx.NewIdRef()
		# Translators: A button in the system tray list dialog to perform left double mouse click.
		leftDoubleClickButton = wx.Button(self, leftDoubleClickButtonID, _("Left &Double Click"))
		buttonsSizer.Add(leftDoubleClickButton)
		rightClickButtonID = wx.NewIdRef()
		# Translators: A button in the system tray list dialog to perform right mouse click.
		rightClickButton = wx.Button(self, rightClickButtonID, _("&Right Click"))
		buttonsSizer.Add(rightClickButton)
		cancelButton = wx.Button(self, wx.ID_CANCEL)
		buttonsSizer.Add(cancelButton)
		# Bind the buttons to perform mouse clicks
		# The "makeBindingClicFunction" just returns a function
		# that performs the passed events. Functional programming at its best.
		# Except for Cancel button that should destroy this dialog.
		self.Bind(
			wx.EVT_BUTTON,
			self.makeBindingClickFunction(winUser.MOUSEEVENTF_LEFTDOWN, winUser.MOUSEEVENTF_LEFTUP),
			id=leftClickButtonID,
		)
		self.Bind(
			wx.EVT_BUTTON,
			self.makeBindingClickFunction(
				winUser.MOUSEEVENTF_LEFTDOWN,
				winUser.MOUSEEVENTF_LEFTUP,
				winUser.MOUSEEVENTF_LEFTDOWN,
				winUser.MOUSEEVENTF_LEFTUP,
			),
			id=leftDoubleClickButtonID,
		)
		self.Bind(
			wx.EVT_BUTTON,
			self.makeBindingClickFunction(winUser.MOUSEEVENTF_RIGHTDOWN, winUser.MOUSEEVENTF_RIGHTUP),
			id=rightClickButtonID,
		)
		self.Bind(wx.EVT_BUTTON, self.onClose, id=wx.ID_CANCEL)
		mainSizer.Add(buttonsSizer)
		mainSizer.Fit(self)
		self.SetSizer(mainSizer)
		leftDoubleClickButton.SetDefault()
		self.CenterOnScreen()

	def onClose(self, evt):
		self.Destroy()

	def makeBindingClickFunction(self, *events):
		def func(event):
			index = self.listBox.GetSelection()
			if 0 <= index < len(self.systray):
				location = self.systray[index][1]
				mouseEvents(location, *events)
			self.Hide()

		return func

	def updateSystray(self, systray, title, label):
		# Clear the label, otherwise a jumble of labels will be shown on screen and via screen review.
		self.tasksLabel.SetLabel("")
		self.SetTitle(title)
		self.tasksLabel.SetLabel(label)
		self.systray = systray
		self.listBox.SetItems([obj[0] for obj in self.systray])
		if self.systray:
			self.listBox.Select(0)
		self.listBox.SetFocus()
