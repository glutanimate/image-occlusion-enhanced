# -*- coding: utf-8 -*-

# Image Occlusion Enhanced Add-on for Anki
#
# Copyright (C) 2016-2020  Aristotelis P. <https://glutanimate.com/>
# Copyright (C) 2012-2015  Tiago Barroso <tmbb@campus.ul.pt>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version, with the additions
# listed at the end of the license file that accompanied this program.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# NOTE: This program is subject to certain additional terms pursuant to
# Section 7 of the GNU Affero General Public License.  You should have
# received a copy of these additional terms immediately following the
# terms and conditions of the GNU Affero General Public License that
# accompanied this program.
#
# If not, please request a copy through one of the means of contact
# listed here: <https://glutanimate.com/contact/>.
#
# Any modifications to this file must keep this entire header intact.

"""
Image Occlusion editor dialog
"""

import os

from anki.hooks import addHook, remHook
from aqt import deckchooser, mw, tagedit, webview
from aqt.qt import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QIcon,
    QKeySequence,
    QLabel,
    QLineEdit,
    QMovie,
    QPlainTextEdit,
    QPushButton,
    QShortcut,
    QSize,
    Qt,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    sip,
    pyqtSignal,
)
from aqt.utils import restoreGeom, saveGeom, askUser

from .config import *
from .consts import *
from .dialogs import ioHelp
from .lang import _


class ImgOccWebPage(webview.AnkiWebPage):
    def acceptNavigationRequest(self, url, navType, isMainFrame):
        return True


class ImgOccWebView(webview.AnkiWebView):

    escape_pressed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self._domDone = False

    def _onBridgeCmd(self, cmd):
        # ignore webchannel messages that arrive after underlying webview
        # deleted
        if sip.isdeleted(self):
            return

        if cmd == "domDone":
            return

        if cmd == "svgEditDone":
            self._domDone = True
            self._maybeRunActions()
        else:
            return self.onBridgeCmd(cmd)

    def runOnLoaded(self, callback):
        self._domDone = False
        self._queueAction("callback", callback)

    def _maybeRunActions(self):
        while self._pendingActions and self._domDone:
            name, args = self._pendingActions.pop(0)

            if name == "eval":
                self._evalWithCallback(*args)
            elif name == "setHtml":
                self._setHtml(*args)
            elif name == "callback":
                callback = args[0]
                callback()
            else:
                raise Exception(
                    _("unknown action: {action_name}").format(action_name=name)
                )

    def onEsc(self):
        self.escape_pressed.emit()


class ApiConfigDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("LLM Tags Configuration")
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("Select Provider:"))
        self.provider_cb = QComboBox()
        self.provider_cb.addItem("OpenAI (gpt-4o-mini)", "https://api.openai.com/v1")
        self.provider_cb.addItem("Maritaca AI (sabiazinho-4)", "https://chat.maritaca.ai/api")
        self.provider_cb.addItem("Custom", "")
        layout.addWidget(self.provider_cb)
        
        layout.addWidget(QLabel("API Base URL:"))
        self.url_edit = QLineEdit("https://api.openai.com/v1")
        layout.addWidget(self.url_edit)
        
        self.provider_cb.currentIndexChanged.connect(self._on_provider_changed)
        
        layout.addWidget(QLabel("API Key:"))
        self.key_edit = QLineEdit()
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.key_edit)
        
        btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)
        
    def _on_provider_changed(self):
        url = self.provider_cb.currentData()
        if url:
            self.url_edit.setText(url)
            
    def set_config(self, api_conf):
        if not api_conf:
            return
            
        url = api_conf.get("api_base_url", "")
        key = api_conf.get("api_key", "")
        
        self.url_edit.setText(url)
        self.key_edit.setText(key)
        
        for i in range(self.provider_cb.count()):
            if self.provider_cb.itemData(i) == url:
                self.provider_cb.setCurrentIndex(i)
                break
            
    def get_config(self):
        return {
            "api_base_url": self.url_edit.text().strip(),
            "api_key": self.key_edit.text().strip()
        }


class ImgOccEdit(QDialog):
    """Main Image Occlusion Editor dialog"""

    def __init__(self, imgoccadd, parent):
        QDialog.__init__(self)
        mw.setupDialogGC(self)
        self.setWindowFlags(Qt.WindowType.Window)
        self.visible = False
        self.imgoccadd = imgoccadd
        self.parent = parent
        self.mode = "add"
        loadConfig(self)
        self.setupUi()
        restoreGeom(self, "imgoccedit")
        try:
            from aqt.gui_hooks import profile_will_close

            profile_will_close.append(self.onProfileUnload)
        except (ImportError, ModuleNotFoundError):
            addHook("unloadProfile", self.onProfileUnload)

    def closeEvent(self, event):
        self._on_close()

    def _on_close(self):
        if mw.pm.profile is not None:
            self.deckChooser.cleanup()
            saveGeom(self, "imgoccedit")
        self.visible = False
        if hasattr(self.svg_edit, "cleanup"):  # 2.1.50+
            self.svg_edit.cleanup()  # type: ignore
        self.svg_edit = None
        del self.svg_edit_anim  # might not be gc'd
        try:
            from aqt.gui_hooks import profile_will_close

            profile_will_close.remove(self.onProfileUnload)
        except (ImportError, ModuleNotFoundError):
            remHook("unloadProfile", self.onProfileUnload)
        QDialog.reject(self)

    def onProfileUnload(self):
        if not sip.isdeleted(self):
            self.close()

    def reject(self):
        if not self.svg_edit:
            return super().reject()
        self.svg_edit.evalWithCallback(
            "svgCanvas.undoMgr.getUndoStackSize() == 0", self._on_reject_callback
        )

    def _on_reject_callback(self, undo_stack_empty: bool):
        if (undo_stack_empty and not self._input_modified()) or askUser(
            "Are you sure you want to close the window? This will discard any unsaved"
            " changes.",
            title="Exit Image Occlusion?",
        ):
            self._on_close()

    def _input_modified(self) -> bool:
        tags_modified = self.tags_edit.isModified()
        fields_modified = any(
            plain_text_edit.document().isModified()  # type: ignore
            for plain_text_edit in self.findChildren(QPlainTextEdit)
        )
        return tags_modified or fields_modified

    def setupUi(self):
        """Set up ImgOccEdit UI"""
        # Main widgets aside from fields
        self.svg_edit = ImgOccWebView(parent=self)
        self.svg_edit._page = ImgOccWebPage(self.svg_edit._onBridgeCmd)
        self.svg_edit.setPage(self.svg_edit._page)

        self.svg_edit.escape_pressed.connect(self.reject)

        self.tags_hbox = QHBoxLayout()
        self.tags_edit = tagedit.TagEdit(self)
        self.tags_label = QLabel(_("Tags"))
        self.tags_label.setFixedWidth(70)
        self.deck_container = QWidget()
        self.deckChooser = deckchooser.DeckChooser(mw, self.deck_container, label=True)
        self.deckChooser.deck.setAutoDefault(False)

        # workaround for tab focus order issue of the tags entry
        # (this particular section is only needed when the quick deck
        # buttons add-on is installed)
        if self.deck_container.layout().children():  # multiple deck buttons
            for i in range(self.deck_container.layout().children()[0].count()):
                try:
                    item = self.deck_container.layout().children()[0].itemAt(i)
                    # remove Tab focus manually:
                    item.widget().setFocusPolicy(Qt.FocusPolicy.ClickFocus)
                    item.widget().setAutoDefault(False)
                except AttributeError:
                    pass

        # Button row widgets
        self.bottom_label = QLabel()
        button_box = QDialogButtonBox(Qt.Orientation.Horizontal, self)
        button_box.setCenterButtons(False)

        image_btn = QPushButton(_("Change &Image"))
        image_btn.clicked.connect(self.changeImage)
        image_btn.setIcon(QIcon(os.path.join(ICONS_PATH, "add.png")))
        image_btn.setIconSize(QSize(16, 16))
        image_btn.setAutoDefault(False)

        self.auto_detect_btn = QPushButton(_("Auto Detect (EasyOCR)"))
        self.auto_detect_btn.clicked.connect(self.runAutoDetect)
        self.auto_detect_btn.setAutoDefault(False)

        self.with_tags_checkbox = QCheckBox(_("with tags"))
        self.with_tags_checkbox.setChecked(False)
        self.with_tags_checkbox.setToolTip(
            _("When checked, the words detected by EasyOCR will be added as Anki tags")
        )
        self.with_tags_checkbox.toggled.connect(self._on_tags_checkbox_toggled)

        self.occl_tp_select = QComboBox()
        self.occl_tp_select.addItem(_("Don't Change"), "Don't Change")
        self.occl_tp_select.addItem(_("Hide All, Guess One"), "Hide All, Guess One")
        self.occl_tp_select.addItem(_("Hide One, Guess One"), "Hide One, Guess One")

        self.edit_btn = button_box.addButton(
            _("&Edit Cards"), QDialogButtonBox.ButtonRole.ActionRole
        )
        self.new_btn = button_box.addButton(
            _("&Add New Cards"), QDialogButtonBox.ButtonRole.ActionRole
        )
        self.ao_btn = button_box.addButton(
            _("Hide &All, Guess One"), QDialogButtonBox.ButtonRole.ActionRole
        )
        self.oa_btn = button_box.addButton(
            _("Hide &One, Guess One"), QDialogButtonBox.ButtonRole.ActionRole
        )
        help_button = button_box.addButton(
            _("&?"), QDialogButtonBox.ButtonRole.ActionRole
        )
        close_button = button_box.addButton(
            _("&Close"), QDialogButtonBox.ButtonRole.RejectRole
        )

        image_tt = _(
            "Switch to a different image while preserving all of the shapes and fields"
        )
        dc_tt = _("Preserve existing occlusion type")
        edit_tt = _("Edit all cards using current mask shapes and field entries")
        new_tt = _("Create new batch of cards without editing existing ones")
        ao_tt = _(
            "Generate cards with nonoverlapping information, where all"
            "<br>labels are hidden on the front and one revealed on the"
            " back"
        )
        oa_tt = _(
            "Generate cards with overlapping information, where one<br>"
            "label is hidden on the front and revealed on the back"
        )
        close_tt = _("Close Image Occlusion Editor without generating cards")

        image_btn.setToolTip(image_tt)
        self.edit_btn.setToolTip(edit_tt)
        self.new_btn.setToolTip(new_tt)
        self.ao_btn.setToolTip(ao_tt)
        self.oa_btn.setToolTip(oa_tt)
        close_button.setToolTip(close_tt)
        self.occl_tp_select.setItemData(0, dc_tt, Qt.ItemDataRole.ToolTipRole)
        self.occl_tp_select.setItemData(1, ao_tt, Qt.ItemDataRole.ToolTipRole)
        self.occl_tp_select.setItemData(2, oa_tt, Qt.ItemDataRole.ToolTipRole)

        for btn in [
            image_btn,
            self.auto_detect_btn,
            self.edit_btn,
            self.new_btn,
            self.ao_btn,
            self.oa_btn,
            help_button,
            close_button,
        ]:
            btn.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
            btn.setDefault(False)
            btn.setAutoDefault(False)

        # self.ao_btn.setDefault(True)

        self.edit_btn.clicked.connect(self.editNote)
        self.new_btn.clicked.connect(self.new)
        self.ao_btn.clicked.connect(self.addAO)
        self.oa_btn.clicked.connect(self.addOA)
        help_button.clicked.connect(self.onHelp)
        close_button.clicked.connect(self.close)

        # Set basic layout up

        # Button row
        bottom_hbox = QHBoxLayout()
        bottom_hbox.setContentsMargins(10, 0, 10, 10)
        bottom_hbox.addWidget(image_btn)
        bottom_hbox.addWidget(self.auto_detect_btn)
        bottom_hbox.addWidget(self.with_tags_checkbox)
        bottom_hbox.insertStretch(3, stretch=1)
        bottom_hbox.addWidget(self.bottom_label)
        bottom_hbox.addWidget(self.occl_tp_select)
        bottom_hbox.addWidget(button_box)

        # Tab 1
        vbox1 = QVBoxLayout()
        vbox1.setContentsMargins(0, 0, 0, 0)

        svg_edit_loader = QLabel(_("Loading..."))
        svg_edit_loader.setAlignment(Qt.AlignmentFlag.AlignCenter)
        loader_icon = os.path.join(ICONS_PATH, "loader.gif")
        anim = QMovie(loader_icon)
        svg_edit_loader.setMovie(anim)
        anim.start()
        self.svg_edit_loader = svg_edit_loader
        self.svg_edit_anim = anim

        vbox1.addWidget(self.svg_edit, stretch=1)
        vbox1.addWidget(self.svg_edit_loader, stretch=1)

        # Tab 2
        # vbox2 fields are variable and added by setupFields() at a later point
        self.vbox2 = QVBoxLayout()

        # Main Tab Widget
        tab1 = QWidget()
        tab1.setContentsMargins(0, 0, 0, 0)
        self.tab2 = QWidget()
        tab1.setLayout(vbox1)
        self.tab2.setLayout(self.vbox2)
        self.tab_widget = QTabWidget()
        self.tab_widget.setContentsMargins(0, 0, 0, 0)
        self.tab_widget.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.tab_widget.addTab(tab1, _("&Masks Editor"))
        self.tab_widget.addTab(self.tab2, _("&Fields"))
        self.tab_widget.setTabToolTip(1, _("Include additional information (optional)"))
        self.tab_widget.setTabToolTip(0, _("Create image occlusion masks (required)"))

        # Main Window
        vbox_main = QVBoxLayout()
        vbox_main.setContentsMargins(0, 5, 0, 5)
        vbox_main.addWidget(self.tab_widget)
        vbox_main.addLayout(bottom_hbox)
        self.setLayout(vbox_main)
        self.setMinimumWidth(640)
        self.tab_widget.setCurrentIndex(0)
        self.svg_edit.setFocus()
        self.showSvgEdit(False)

        # Define and connect key bindings

        # Field focus hotkeys
        for i in range(1, 10):
            QShortcut(QKeySequence("Ctrl+%i" % i), self).activated.connect(
                lambda f=i - 1: self.focusField(f)
            )
        # Other hotkeys
        QShortcut(QKeySequence("Ctrl+Return"), self).activated.connect(
            lambda: self.defaultAction(True)
        )
        QShortcut(QKeySequence("Ctrl+Shift+Return"), self).activated.connect(
            lambda: self.addOA(True)
        )
        QShortcut(QKeySequence("Ctrl+Tab"), self).activated.connect(self.switchTabs)
        QShortcut(QKeySequence("Ctrl+r"), self).activated.connect(self.resetMainFields)
        QShortcut(QKeySequence("Ctrl+Shift+r"), self).activated.connect(
            self.resetAllFields
        )
        QShortcut(QKeySequence("Ctrl+Shift+t"), self).activated.connect(self.focusTags)
        QShortcut(QKeySequence("Ctrl+f"), self).activated.connect(self.fitImageCanvas)

    # Various actions that act on / interact with the ImgOccEdit UI:

    # Note actions
    
    def _on_tags_checkbox_toggled(self, checked):
        if not checked:
            return
            
        api_conf = mw.pm.profile.get("imgocc_llm_api")
        
        # Auto-migrate broken Maritalk URL
        if api_conf and api_conf.get("api_base_url") == "https://chat.maritalk.com.br/v1":
            api_conf["api_base_url"] = "https://chat.maritaca.ai/api"
            mw.pm.profile["imgocc_llm_api"] = api_conf
            
        dialog = ApiConfigDialog(self)
        if api_conf:
            dialog.set_config(api_conf)
            
        if dialog.exec():
            api_conf = dialog.get_config()
            if not api_conf["api_key"]:
                from aqt.utils import showInfo
                showInfo("API Key is required to use the tag generation feature.")
                self.with_tags_checkbox.setChecked(False)
                return
            mw.pm.profile["imgocc_llm_api"] = api_conf
            
            # Immediately start tag generation if we have an image loaded
            if self.imgoccadd.image_path:
                self._generate_tags_from_llm(api_conf)
        else:
            self.with_tags_checkbox.setChecked(False)
            
    def _generate_tags_from_llm(self, api_conf):
        from . import llm_tags
        from aqt.utils import tooltip
        
        image_path = self.imgoccadd.image_path
        tooltip(_("Generating tags with AI... Please wait."))
        self.with_tags_checkbox.setEnabled(False)
        
        def background_task():
            return llm_tags.get_tags_from_image(
                image_path,
                api_conf["api_key"],
                api_conf["api_base_url"]
            )
            
        def on_done(future):
            self.with_tags_checkbox.setEnabled(True)
            try:
                clean_tags = future.result()
                if clean_tags:
                    current_tags = self.tags_edit.text().strip()
                    existing = set(current_tags.split()) if current_tags else set()
                    for t in clean_tags:
                        existing.add(t)
                    self.tags_edit.setText(" ".join(sorted(existing)))
                    tooltip(f"✓ {len(clean_tags)} tags generated!")
                else:
                    tooltip(_("AI returned no tags."))
            except Exception as e:
                from aqt.utils import showInfo
                import traceback
                traceback.print_exc()
                showInfo(f"Tag generation failed: {str(e)}")
                
        mw.taskman.run_in_background(background_task, on_done)

    def runAutoDetect(self):
        if not self.imgoccadd.image_path:
            return
            
        from . import auto_occlusion
        from . import llm_tags
        import json
        import concurrent.futures
        from aqt.utils import tooltip, showInfo
        
        use_tags = self.with_tags_checkbox.isChecked()
        api_conf = None
        if use_tags:
            api_conf = mw.pm.profile.get("imgocc_llm_api")
            
            # Auto-migrate broken Maritalk URL
            if api_conf and api_conf.get("api_base_url") == "https://chat.maritalk.com.br/v1":
                api_conf["api_base_url"] = "https://chat.maritaca.ai/api"
                mw.pm.profile["imgocc_llm_api"] = api_conf
                
            if not api_conf or not api_conf.get("api_key"):
                use_tags = False
        
        self.auto_detect_btn.setEnabled(False)
        self.auto_detect_btn.setText(_("Detecting..."))
        tooltip(_("Analyzing image... Please wait."))
        
        # We need to run the worker in background
        image_path = self.imgoccadd.image_path
        
        def background_task():
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                future_ocr = executor.submit(auto_occlusion.perform_ocr, image_path)
                
                future_tags = None
                if use_tags and api_conf:
                    future_tags = executor.submit(llm_tags.get_tags_from_image, image_path, api_conf["api_key"], api_conf["api_base_url"])
                
                # Wait for OCR to finish
                regions = future_ocr.result()
                
                # Wait for Tags to finish
                detected_texts = []
                if future_tags:
                    try:
                        detected_texts = future_tags.result()
                    except Exception as e:
                        print(f"LLM Tag generation failed: {e}")
                        
                return {"regions": regions, "texts": detected_texts}
            
        def on_done(future):
            self.auto_detect_btn.setEnabled(True)
            self.auto_detect_btn.setText(_("Auto Detect (EasyOCR)"))
            
            try:
                result = future.result()
                if not result or not result.get("regions"):
                    tooltip(_("No text regions detected."))
                    return

                regions = result["regions"]
                detected_texts = result.get("texts", [])
                    
                tooltip(f"✓ Detected {len(regions)} regions!")
                
                # Get the current fill and stroke colors used by IOE
                ofill = self.imgoccadd.sconf["ofill"]
                scol = self.imgoccadd.sconf["scol"]
                swidth = self.imgoccadd.sconf["swidth"]
                
                # Prepend '#' if needed (IOE stores colors without '#')
                if not ofill.startswith("#"):
                    ofill = f"#{ofill}"
                if not scol.startswith("#"):
                    scol = f"#{scol}"
                
                # We need to generate JS to add these rectangles.
                js_commands = []
                for idx, region in enumerate(regions):
                    rect_json = {
                        "element": "rect",
                        "attr": {
                            "x": region["left"],
                            "y": region["top"],
                            "width": region["width"],
                            "height": region["height"],
                            "fill": ofill,
                            "stroke": scol,
                            "stroke-width": swidth,
                            "class": "qshape"
                        }
                    }
                    json_str = json.dumps(rect_json)
                    js_commands.append(f"svgCanvas.addSvgElementFromJson({json_str});")
                    
                full_js = "svgCanvas.clearSelection();\n" + "\n".join(js_commands)
                self.svg_edit.eval(full_js)
                
                # If 'with tags' is checked, add detected words as Anki tags
                if use_tags and detected_texts:
                    import re
                    # Clean each word: lowercase, remove special chars, replace spaces with _
                    clean_tags = []
                    for text in detected_texts:
                        # Replace spaces/hyphens with underscore, keep alphanumerics
                        tag = re.sub(r'[^\w\s-]', '', text)  # remove special chars
                        tag = re.sub(r'[\s-]+', '_', tag.strip())  # spaces/hyphens -> _
                        tag = tag.lower()
                        if tag:
                            clean_tags.append(tag)
                    
                    if clean_tags:
                        # Get current tags text and append new ones
                        current_tags = self.tags_edit.text().strip()
                        existing = set(current_tags.split()) if current_tags else set()
                        for t in clean_tags:
                            existing.add(t)
                        self.tags_edit.setText(" ".join(sorted(existing)))
                
            except Exception as e:
                import traceback
                traceback.print_exc()
                showInfo(f"Auto-detection failed: {str(e)}")
                
        mw.taskman.run_in_background(background_task, on_done)

    def changeImage(self):
        self.imgoccadd.onChangeImage()
        self.fitImageCanvas()
        self.fitImageCanvas(delay=100)

    def defaultAction(self, close):
        if self.mode == "add":
            self.addAO(close)
        else:
            self.editNote()

    def addAO(self, close=False):
        self.imgoccadd.onAddNotesButton("ao", close)

    def addOA(self, close=False):
        self.imgoccadd.onAddNotesButton("oa", close)

    def new(self, close=False):
        choice = self.occl_tp_select.currentData()
        self.imgoccadd.onAddNotesButton(choice, close)

    def editNote(self):
        choice = self.occl_tp_select.currentData()
        self.imgoccadd.onEditNotesButton(choice)

    def onHelp(self):
        if self.mode == "add":
            ioHelp("add", parent=self)
        else:
            ioHelp("edit", parent=self)

    # Window state

    def resetFields(self):
        """Reset all widgets. Needed for changes to the note type"""
        layout = self.vbox2
        for i in reversed(list(range(layout.count()))):
            item = layout.takeAt(i)
            layout.removeItem(item)
            if item.widget():
                item.widget().setParent(None)
            elif item.layout():
                sublayout = item.layout()
                sublayout.setParent(None)
                for i in reversed(list(range(sublayout.count()))):
                    subitem = sublayout.takeAt(i)
                    sublayout.removeItem(subitem)
                    subitem.widget().setParent(None)
        self.tags_hbox.setParent(None)

    def setupFields(self, flds):
        """Setup dialog text edits based on note type fields"""
        self.tedit = {}
        self.tlabel = {}
        self.flds = flds
        for i in flds:
            if i["name"] in self.ioflds_priv:
                continue
            hbox = QHBoxLayout()
            tedit = QPlainTextEdit()
            label = QLabel(i["name"])
            hbox.addWidget(label)
            hbox.addWidget(tedit)
            tedit.setTabChangesFocus(True)
            tedit.setMinimumHeight(40)
            label.setFixedWidth(70)
            self.tedit[i["name"]] = tedit
            self.tlabel[i["name"]] = label
            self.vbox2.addLayout(hbox)

        self.tags_hbox.addWidget(self.tags_label)
        self.tags_hbox.addWidget(self.tags_edit)
        self.vbox2.addLayout(self.tags_hbox)
        self.vbox2.addWidget(self.deck_container)
        # switch Tab focus order of deckchooser and tags_edit (
        # for some reason it's the wrong way around by default):
        self.tab2.setTabOrder(self.tags_edit, self.deckChooser.deck)

    def switchToMode(self, mode):
        """Toggle between add and edit layouts"""
        hide_on_add = [self.occl_tp_select, self.edit_btn, self.new_btn]
        hide_on_edit = [self.ao_btn, self.oa_btn]
        self.mode = mode
        for i in list(self.tedit.values()):
            i.show()
        for i in list(self.tlabel.values()):
            i.show()
        if mode == "add":
            for i in hide_on_add:
                i.hide()
            for i in hide_on_edit:
                i.show()
            dl_txt = _("Deck")
            ttl = _("Image Occlusion Enhanced - Add Mode")
            bl_txt = _("Add Cards:")
        else:
            for i in hide_on_add:
                i.show()
            for i in hide_on_edit:
                i.hide()
            for i in self.sconf["skip"]:
                if i in list(self.tedit.keys()):
                    self.tedit[i].hide()
                    self.tlabel[i].hide()
            dl_txt = _("Deck for <i>Add new cards</i>")
            ttl = _("Image Occlusion Enhanced - Editing Mode")
            bl_txt = _("Type:")
        self.deckChooser.deckLabel.setText(dl_txt)
        self.setWindowTitle(ttl)
        self.bottom_label.setText(bl_txt)

    def showSvgEdit(self, state):
        if not state:
            self.svg_edit.hide()
            self.svg_edit_anim.start()
            self.svg_edit_loader.show()
        else:
            self.svg_edit_anim.stop()
            self.svg_edit_loader.hide()
            self.svg_edit.show()

    # Other actions

    def switchTabs(self):
        currentTab = self.tab_widget.currentIndex()
        if currentTab == 0:
            self.tab_widget.setCurrentIndex(1)
            if isinstance(QApplication.focusWidget(), QPushButton):
                self.tedit[self.ioflds["hd"]].setFocus()
        else:
            self.tab_widget.setCurrentIndex(0)

    def focusField(self, idx):
        """Focus field in vbox2 layout by index number"""
        self.tab_widget.setCurrentIndex(1)
        target_item = self.vbox2.itemAt(idx)
        if not target_item:
            return
        target_layout = target_item.layout()
        target_widget = target_item.widget()
        if target_layout:
            target = target_layout.itemAt(1).widget()
        elif target_widget:
            target = target_widget
        target.setFocus()

    def focusTags(self):
        self.tab_widget.setCurrentIndex(1)
        self.tags_edit.setFocus()

    def resetMainFields(self):
        """Reset all fields aside from sticky ones"""
        for i in self.flds:
            fn = i["name"]
            if fn in self.ioflds_priv or fn in self.ioflds_prsv:
                continue
            self.tedit[fn].setPlainText("")

    def resetAllFields(self):
        """Reset all fields"""
        self.resetMainFields()
        for i in self.ioflds_prsv:
            self.tedit[i].setPlainText("")

    def fitImageCanvas(self, delay: int = 5):
        self.svg_edit.eval(
            f"""
setTimeout(function(){{
    svgCanvas.zoomChanged('', 'canvas');
}}, {delay})
"""
        )
