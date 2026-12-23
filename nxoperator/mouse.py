"""NX 2606 viewport mouse operations, wrapped as objects.

The catalogue below records every pointer operation that was exercised in the
real NX 2606 viewports (Modeling, Sketch, PMI, Assembly and Drafting) while
building ``docs/nx-mouse-manual.md``.  Each operation is a :class:`MouseAction`
object carrying its button / modifier chord, its observed effect, the modules
where it was seen and the evidence screenshot name from the ``nx`` release.

``op.mouse`` returns a :class:`ViewportMouse`; the high-level methods are the
callable form of the catalogue::

    op = NXOperator("Designcenter")
    op.mouse.select(900, 400)                  # MB1 click
    op.mouse.add_select(1080, 720)             # Ctrl + MB1 click
    op.mouse.box_select(600, 250, 1000, 800)   # MB1 drag rubber band
    op.mouse.edit(900, 390)                    # MB1 double-click -> edit feature
    op.mouse.context_menu(400, 300)            # MB3 click -> context menu
    op.mouse.rotate(900, 500, dx=150, dy=60)   # MB2 drag
    op.mouse.pan(900, 500, dx=150, dy=60)      # Shift + MB2 drag
    op.mouse.zoom_drag(900, 500, dx=150, dy=60)# Ctrl + MB2 drag
    op.mouse.zoom(3, at=(900, 500))            # wheel

In NX 2606 the 3D viewports share one navigation scheme: **MB2 rotates,
Shift+MB2 pans, Ctrl+MB2 zooms**; MB3 opens the context menu and MB1 drag
rubber-band selects.  Drafting is the exception: MB2 drag pans the sheet.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from . import input as _input

__all__ = [
    "MouseButton",
    "MouseModifier",
    "MouseAction",
    "ViewportMouse",
    "LEFT",
    "MIDDLE",
    "RIGHT",
    "WHEEL",
    "CTRL",
    "SHIFT",
    "ALT",
    "ALL_MODULES",
    "THREE_D_MODULES",
    "NX_MOUSE_ACTIONS",
]


@dataclass(frozen=True)
class MouseButton:
    """One physical mouse button (or the wheel) as an object."""

    name: str
    label: str
    short: str

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.short


LEFT = MouseButton("left", "左键", "MB1")
MIDDLE = MouseButton("middle", "中键", "MB2")
RIGHT = MouseButton("right", "右键", "MB3")
WHEEL = MouseButton("wheel", "滚轮", "Wheel")

_BUTTONS = {button.name: button for button in (LEFT, MIDDLE, RIGHT, WHEEL)}


@dataclass(frozen=True)
class MouseModifier:
    """A keyboard modifier held around a mouse event."""

    name: str
    label: str

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.label


CTRL = MouseModifier("ctrl", "Ctrl")
SHIFT = MouseModifier("shift", "Shift")
ALT = MouseModifier("alt", "Alt")

_MODIFIERS = {modifier.name: modifier for modifier in (CTRL, SHIFT, ALT)}

ALL_MODULES = ("Modeling", "Sketch", "PMI", "Assembly", "Drafting")
THREE_D_MODULES = ("Modeling", "Sketch", "PMI", "Assembly")


@dataclass(frozen=True)
class MouseAction:
    """A discovered mouse operation: chord, observed NX effect and evidence."""

    name: str
    label: str
    gesture: str
    buttons: tuple[MouseButton, ...]
    modifiers: tuple[MouseModifier, ...]
    nx_effect: str
    modules: tuple[str, ...]
    evidence: tuple[str, ...] = ()

    @property
    def chord(self) -> str:
        parts = [modifier.label for modifier in self.modifiers]
        parts.extend(button.short for button in self.buttons)
        return " + ".join(parts) if parts else self.gesture

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "label": self.label,
            "gesture": self.gesture,
            "chord": self.chord,
            "buttons": [button.name for button in self.buttons],
            "modifiers": [modifier.name for modifier in self.modifiers],
            "nx_effect": self.nx_effect,
            "modules": list(self.modules),
            "evidence": list(self.evidence),
        }


def _action(
    name: str,
    label: str,
    gesture: str,
    buttons: tuple[MouseButton, ...],
    modifiers: tuple[MouseModifier, ...],
    nx_effect: str,
    modules: tuple[str, ...],
    evidence: tuple[str, ...] = (),
) -> MouseAction:
    return MouseAction(name, label, gesture, buttons, modifiers, nx_effect,
                       modules, evidence)


# The catalogue is the machine-readable form of the manual.  Evidence names
# are files inside nx-mouse-evidence.zip (release tag ``nx``).
NX_MOUSE_ACTIONS: tuple[MouseAction, ...] = (
    _action("hover", "悬停预高亮", "hover", (), (),
            "光标悬停在面/边上时对象预高亮并显示名称提示（如 Revolve(3)）；"
            "草图里显示图元名称与约束预览。", ("Modeling", "Sketch"),
            ("c01-hover-top-face.png", "s02-hover-line.png")),
    _action("select", "左键单击选择", "click", (LEFT,), (),
            "选择光标下的面、特征、草图曲线、组件、PMI 标注或图纸对象；"
            "再次单击空白处清除选择。", ALL_MODULES,
            ("c02-click-top-face.png", "s03-click-line.png",
             "p11-pmi-click-label.png", "as01-click-component.png",
             "dr11-drafting-click-view.png")),
    _action("add_select", "Ctrl+左键加选", "click", (LEFT,), (CTRL,),
            "把光标下对象加入当前选择集，可累计选择多个对象/面。", THREE_D_MODULES,
            ("c03-ctrl-click-front-face.png", "m03-ctrl-click-side-face.png")),
    _action("toggle_select", "Shift+左键切换选择", "click", (LEFT,), (SHIFT,),
            "从当前选择集中移除已选对象（切换选择状态）。", THREE_D_MODULES,
            ("c04-shift-click-deselect.png", "as03-shift-click.png")),
    _action("box_select", "左键拖拽框选", "drag", (LEFT,), (),
            "在视口任意位置按住左键拖动出现红色橡皮筋矩形，框内对象被选择；"
            "草图模式选择框内曲线。", ALL_MODULES,
            ("c06a-lmb-drag-box-mid.png", "c06b-lmb-drag-box-result.png",
             "e-lmb-drag-on-face-mid.png", "s-lmb-box-mid.png",
             "p15-pmi-box-mid.png", "as04-box-mid.png",
             "dr15-drafting-box-mid.png")),
    _action("shift_box_select", "Shift+左键拖拽框选", "drag", (LEFT,), (SHIFT,),
            "Shift 不改变左键拖拽的框选语义，仍显示橡皮筋并选择框内对象。",
            THREE_D_MODULES, ("e-shift-lmb-mid.png", "e-shift-lmb-after.png")),
    _action("ctrl_box_select", "Ctrl+左键拖拽框选", "drag", (LEFT,), (CTRL,),
            "Ctrl 不把左键拖拽变成旋转；仍为橡皮筋框选。", THREE_D_MODULES,
            ("e-ctrl-lmb-mid.png", "e-ctrl-lmb-after.png")),
    _action("alt_lmb_drag", "Alt+左键拖拽", "drag", (LEFT,), (ALT,),
            "未观察到视图导航变化；Alt 不是左键拖拽的视图修饰键。",
            THREE_D_MODULES, ("e-alt-lmb-before.png", "e-alt-lmb-after.png")),
    _action("edit_feature", "左键双击编辑特征", "double-click", (LEFT,), (),
            "双击实体特征面执行默认动作：打开该特征的编辑对话框（如 Revolve）。",
            ("Modeling",),
            ("c07a-dblclick-face.png", "m08-dblclick-face.png")),
    _action("sketch_move_entity", "左键拖动草图图元", "drag", (LEFT,), (),
            "在草图选择工具下按住曲线拖动，图元随光标移动并实时求解约束。",
            ("Sketch",), ("s14-drag-line-mid.png", "s15-drag-line-after.png")),
    _action("context_command", "命令中右键上下文菜单", "click", (RIGHT,), (),
            "命令进行中右键打开命令上下文菜单（如 Line 的 Arc/Break Chain/"
            "Lock Length/Lock Angle/Chain Curves/Create Reference Geometry/Line "
            "Output Type），命令保持活动。", ("Sketch",),
            ("s06-rmb-during-line.png",)),
    _action("context_view", "右键空白处上下文菜单", "click", (RIGHT,), (),
            "打开 View Shortcut Menu：Refresh/Fit/Zoom/Pan/Rotate/Update Display/"
            "Restore/Lock Rotations/Display Style/Shaded Type/Background/Work View/"
            "Orient View/Snap View/Set Rotation Reference/Repeat Command 等。",
            ALL_MODULES,
            ("d-rmb-empty.png", "s04-rmb-empty.png", "as07-rmb-empty.png",
             "dr14-drafting-rmb-view.png")),
    _action("context_object", "右键对象上下文菜单", "click", (RIGHT,), (),
            "打开对象专用上下文菜单与快捷工具栏（特征：隐藏父项/编辑参数/回滚编辑/"
            "指定特征颜色/属性；PMI：标注专用菜单；组件：装配组件菜单）。",
            ALL_MODULES,
            ("d-rmb-face.png", "c09-rmb-face.png", "c10-rmb-selected-face.png",
             "p12-pmi-rmb-label.png", "as06-rmb-component.png",
             "s13-rmb-line.png")),
    _action("context_hold_drag", "右键按住拖动", "drag", (RIGHT,), (),
            "按住右键拖动时显示一个小型图标弹出面板，松开即消失，不改变视图。",
            THREE_D_MODULES, ("e-rmb-drag-mid.png", "e-rmb-drag-after.png")),
    _action("context_double", "右键双击", "double-click", (RIGHT,), (),
            "打开 View Shortcut Menu（与单击空白处相同）。", THREE_D_MODULES,
            ("e-rmb-doubleclick.png",)),
    _action("rotate", "中键拖动旋转", "drag", (MIDDLE,), (),
            "绕视图中心旋转模型/视图；每像素约 0.7°。", THREE_D_MODULES,
            ("c15a-mmb-drag-rotate-mid.png", "c15b-mmb-drag-rotate.png",
             "s-mmb-rotate-mid.png", "as08-rotate-mid.png")),
    _action("pan", "Shift+中键拖动平移", "drag", (MIDDLE,), (SHIFT,),
            "平移视图（光标拖动方向与视图移动方向一致）。", THREE_D_MODULES,
            ("c16a-shift-mmb-drag-pan-mid.png", "c16b-shift-mmb-drag-pan.png",
             "s-shift-mmb-pan-after.png")),
    _action("zoom_drag", "Ctrl+中键拖动缩放", "drag", (MIDDLE,), (CTRL,),
            "动态缩放视图。", THREE_D_MODULES,
            ("c17a-ctrl-mmb-drag-zoom-mid.png", "c17b-ctrl-mmb-drag-zoom.png",
             "s-ctrl-mmb-zoom-after.png")),
    _action("alt_mmb", "Alt+中键拖动", "drag", (MIDDLE,), (ALT,),
            "仍表现为绕视图中心旋转（Alt 不改变中键旋转）。", THREE_D_MODULES,
            ("c18a-alt-mmb-drag-mid.png", "c18b-alt-mmb-drag.png")),
    _action("pan_chord", "中键+右键拖动平移", "chord-drag", (MIDDLE, RIGHT), (),
            "两键同时按住拖动平移视图。", THREE_D_MODULES,
            ("e-mmb-rmb-mid.png", "e-mmb-rmb-after.png")),
    _action("zoom_chord", "左键+中键拖动缩放", "chord-drag", (LEFT, MIDDLE), (),
            "两键同时按住拖动缩放视图。", THREE_D_MODULES,
            ("e-lmb-mmb-mid.png", "e-lmb-mmb-after.png")),
    _action("zoom", "滚轮缩放", "wheel", (WHEEL,), (),
            "以光标位置为中心逐格缩放视图。", ALL_MODULES,
            ("c19-wheel-up-3.png", "s-wheel-up-3.png")),
    _action("shift_wheel", "Shift+滚轮", "wheel", (WHEEL,), (SHIFT,),
            "未观察到视图变化。", THREE_D_MODULES,
            ("c20-shift-wheel-up-3.png",)),
    _action("ctrl_wheel", "Ctrl+滚轮", "wheel", (WHEEL,), (CTRL,),
            "未观察到视图变化。", THREE_D_MODULES,
            ("c21-ctrl-wheel-up-3.png",)),
    _action("alt_wheel", "Alt+滚轮", "wheel", (WHEEL,), (ALT,),
            "未观察到视图变化。", THREE_D_MODULES,
            ("c22-alt-wheel-up-3.png",)),
    _action("middle_click", "中键单击", "click", (MIDDLE,), (),
            "空闲视口中单击中键无可观察动作（不旋转、不选择）。",
            THREE_D_MODULES, ("c13-mmb-click-empty.png", "c14-mmb-click-face.png")),
    _action("pmi_select", "左键单击 PMI 标注", "click", (LEFT,), (),
            "选择 PMI 标注：标注与引线高亮，关联几何以绿色高亮；在 MBD "
            "Navigator 中同步选中。", ("PMI",),
            ("p11-pmi-click-label.png", "pmi03-click-label.png")),
    _action("pmi_move", "左键拖动 PMI 标注", "drag", (LEFT,), (),
            "拖动标注文字或引线移动标注位置（placement 更新）。", ("PMI",),
            ("p13-pmi-drag-label-mid.png", "p14-pmi-drag-label-after.png",
             "pmi04-drag-label-mid.png", "pmi04-drag-label-after.png")),
    _action("pmi_context", "右键 PMI 标注", "click", (RIGHT,), (),
            "打开 PMI 标注专用菜单（如 Annotations.PmiDiameterDimension）"
            "与标注快捷工具栏。", ("PMI",),
            ("p12-pmi-rmb-label.png",)),
    _action("assembly_select", "左键单击装配组件", "click", (LEFT,), (),
            "选择整个组件（组件全部几何高亮）；加选/减选同上。",
            ("Assembly",),
            ("as01-click-component.png", "as02-ctrl-click.png",
             "as03-shift-click.png")),
    _action("assembly_context", "右键装配组件", "click", (RIGHT,), (),
            "打开装配组件上下文菜单（Select from List/Deselect/Hide/Show/"
            "Make Work Part/Edit/属性等）与组件快捷工具栏。", ("Assembly",),
            ("as06-rmb-component.png",)),
    _action("drafting_select", "左键单击图纸对象", "click", (LEFT,), (),
            "选择图纸/视图中的对象（如 Drafting Point）；支持框选与右键菜单。",
            ("Drafting",), ("dr11-drafting-click-view.png",
                            "dr15-drafting-box-mid.png")),
    _action("drafting_pan", "中键拖动图纸平移", "drag", (MIDDLE,), (),
            "Drafting 中中键拖动表现为平移图纸（不是三维旋转）。", ("Drafting",),
            ("dr17-drafting-mmb-mid.png", "dr18-drafting-mmb-after.png")),
)


def _button(value: MouseButton | str) -> MouseButton:
    if isinstance(value, MouseButton):
        return value
    try:
        return _BUTTONS[str(value).strip().lower()]
    except KeyError as error:
        raise ValueError(f"unknown mouse button {value!r}") from error


def _modifiers(values: Iterable[MouseModifier | str]) -> tuple[MouseModifier, ...]:
    result: list[MouseModifier] = []
    for value in values:
        if isinstance(value, MouseModifier):
            result.append(value)
            continue
        try:
            result.append(_MODIFIERS[str(value).strip().lower()])
        except KeyError as error:
            raise ValueError(f"unknown mouse modifier {value!r}") from error
    return tuple(result)


def _modifier_keys(values: Iterable[MouseModifier | str]) -> tuple[str, ...]:
    return tuple(modifier.name for modifier in _modifiers(values))


class ViewportMouse:
    """Callable mouse operations for the NX viewport.

    The object exposes the four primitives (``click``, ``drag``,
    ``chord_drag`` and ``wheel``), the NX-named operations built on them
    (``select``, ``box_select``, ``rotate``, ``pan``, ``zoom`` ...) and the
    discovered operation catalogue (:attr:`actions`).
    """

    def __init__(self, operator) -> None:
        self.operator = operator
        self.actions = NX_MOUSE_ACTIONS
        self._by_name = {action.name: action for action in NX_MOUSE_ACTIONS}

    # ------------------------------------------------------------------ catalogue
    def find(self, name: str) -> MouseAction:
        """Return the :class:`MouseAction` with this operation name."""
        action = self._by_name.get(name)
        if action is None:
            raise LookupError(f"unknown mouse action {name!r}")
        return action

    def actions_for(self, module: str) -> tuple[MouseAction, ...]:
        """Return the operations observed in one NX module."""
        key = module.strip().lower()
        return tuple(
            action for action in self.actions
            if key in (item.lower() for item in action.modules)
        )

    def perform(self, name: str, x: int, y: int, *, dx: int = 0, dy: int = 0,
                notches: int = 0, steps: int = 20, duration: float = 0.35) -> MouseAction:
        """Execute a catalogued operation by name and return its object.

        ``x``/``y`` is the starting screen point; drags end at
        ``(x + dx, y + dy)``.  For wheel operations ``notches`` is the wheel
        delta.
        """
        action = self.find(name)
        if action.gesture == "hover":
            self.hover(x, y)
        elif action.gesture == "click":
            self.click(x, y, button=action.buttons[0], modifiers=action.modifiers)
        elif action.gesture == "double-click":
            self.click(x, y, button=action.buttons[0], modifiers=action.modifiers,
                       count=2)
        elif action.gesture == "drag":
            self.drag(x, y, x + dx, y + dy, button=action.buttons[0],
                      modifiers=action.modifiers, steps=steps, duration=duration)
        elif action.gesture == "chord-drag":
            self.chord_drag(x, y, x + dx, y + dy,
                            buttons=action.buttons, modifiers=action.modifiers,
                            steps=steps, duration=duration)
        elif action.gesture == "wheel":
            self.wheel(notches, at=(x, y), modifiers=action.modifiers)
        else:  # pragma: no cover - the catalogue has no other gestures
            raise ValueError(f"unsupported gesture {action.gesture!r}")
        return action

    # ------------------------------------------------------------------ primitives
    def move(self, x: int, y: int) -> tuple[int, int]:
        """Move the pointer without pressing a button."""
        return self.operator.move(x, y)

    def hover(self, x: int, y: int, *, settle: float = 0.8) -> None:
        """Move to a point and wait for NX preselection/pre-highlight."""
        self.operator.move(x, y)
        self.operator.wait(settle)

    def click(self, x: int, y: int, *, button: MouseButton | str = LEFT,
              modifiers: Iterable[MouseModifier | str] = (), count: int = 1,
              settle: float = 0.25) -> None:
        """Move, press and release one button, with optional modifiers."""
        target = _button(button)
        mods = _modifiers(modifiers)
        if mods:
            self.operator.modified_click(
                x, y, modifiers=[modifier.name for modifier in mods],
                button=target.name,
            )
            if count > 1:
                for _ in range(count - 1):
                    self.operator.modified_click(
                        x, y, modifiers=[modifier.name for modifier in mods],
                        button=target.name,
                    )
        else:
            self.operator.click(x, y, button=target.name, count=count)
        self.operator.wait(settle)

    def double_click(self, x: int, y: int, *,
                     button: MouseButton | str = LEFT,
                     modifiers: Iterable[MouseModifier | str] = (),
                     settle: float = 0.25) -> None:
        """Left/right/middle double click."""
        self.click(x, y, button=button, modifiers=modifiers, count=2,
                   settle=settle)

    def drag(self, x1: int, y1: int, x2: int, y2: int, *,
             button: MouseButton | str = LEFT,
             modifiers: Iterable[MouseModifier | str] = (),
             steps: int = 20, duration: float = 0.35,
             settle: float = 0.2) -> None:
        """Press one button, drag through intermediate points, release."""
        target = _button(button)
        self.operator.drag(
            x1, y1, x2, y2, button=target.name, steps=steps,
            duration=duration,
            modifiers=_modifier_keys(modifiers),
        )
        self.operator.wait(settle)

    def chord_drag(self, x1: int, y1: int, x2: int, y2: int, *,
                   buttons: Iterable[MouseButton | str] = (MIDDLE, RIGHT),
                   modifiers: Iterable[MouseModifier | str] = (),
                   steps: int = 20, duration: float = 0.35,
                   settle: float = 0.2) -> None:
        """Drag while holding several mouse buttons (NX button chords)."""
        names = tuple(_button(button).name for button in buttons)
        self.operator.chord_drag(
            x1, y1, x2, y2, buttons=names, steps=steps, duration=duration,
            modifiers=_modifier_keys(modifiers),
        )
        self.operator.wait(settle)

    def wheel(self, notches: int, *, at: tuple[int, int] | None = None,
              modifiers: Iterable[MouseModifier | str] = (),
              settle: float = 0.25) -> None:
        """Rotate the wheel by ``notches`` (positive = away from the user)."""
        self.operator.scroll(
            notches, at=at, modifiers=_modifier_keys(modifiers)
        )
        self.operator.wait(settle)

    # ------------------------------------------------------------------ NX operations
    def select(self, x: int, y: int) -> None:
        """MB1 click: select the object under the cursor."""
        self.click(x, y, button=LEFT)

    def add_select(self, x: int, y: int) -> None:
        """Ctrl + MB1 click: add the object to the selection."""
        self.click(x, y, button=LEFT, modifiers=(CTRL,))

    def toggle_select(self, x: int, y: int) -> None:
        """Shift + MB1 click: toggle/remove the object from the selection."""
        self.click(x, y, button=LEFT, modifiers=(SHIFT,))

    def box_select(self, x1: int, y1: int, x2: int, y2: int, *,
                   modifiers: Iterable[MouseModifier | str] = ()) -> None:
        """MB1 drag: rubber-band (box) select."""
        self.drag(x1, y1, x2, y2, button=LEFT, modifiers=modifiers)

    def edit(self, x: int, y: int) -> None:
        """MB1 double-click: run the default action (edit the feature)."""
        self.double_click(x, y, button=LEFT)

    def context_menu(self, x: int, y: int) -> None:
        """MB3 click: open the view or object context menu."""
        self.click(x, y, button=RIGHT)

    def rotate(self, x: int, y: int, *, dx: int, dy: int,
               steps: int = 20, duration: float = 0.35) -> None:
        """MB2 drag: orbit the view around its center."""
        self.drag(x, y, x + dx, y + dy, button=MIDDLE, steps=steps,
                  duration=duration)

    def pan(self, x: int, y: int, *, dx: int, dy: int,
            steps: int = 20, duration: float = 0.35) -> None:
        """Shift + MB2 drag: pan the view."""
        self.drag(x, y, x + dx, y + dy, button=MIDDLE, modifiers=(SHIFT,),
                  steps=steps, duration=duration)

    def zoom_drag(self, x: int, y: int, *, dx: int, dy: int,
                  steps: int = 20, duration: float = 0.35) -> None:
        """Ctrl + MB2 drag: dynamic zoom."""
        self.drag(x, y, x + dx, y + dy, button=MIDDLE, modifiers=(CTRL,),
                  steps=steps, duration=duration)

    def zoom(self, notches: int, *, at: tuple[int, int] | None = None) -> None:
        """Wheel: zoom about the cursor."""
        self.wheel(notches, at=at)

    def pan_chord(self, x: int, y: int, *, dx: int, dy: int,
                  steps: int = 20, duration: float = 0.35) -> None:
        """MB2 + MB3 drag: pan."""
        self.chord_drag(x, y, x + dx, y + dy, buttons=(MIDDLE, RIGHT),
                        steps=steps, duration=duration)

    def zoom_chord(self, x: int, y: int, *, dx: int, dy: int,
                   steps: int = 20, duration: float = 0.35) -> None:
        """MB1 + MB2 drag: zoom."""
        self.chord_drag(x, y, x + dx, y + dy, buttons=(LEFT, MIDDLE),
                        steps=steps, duration=duration)

    def sketch_move_entity(self, x: int, y: int, *, dx: int, dy: int) -> None:
        """Sketch only: MB1 drag a curve/point to move it."""
        self.drag(x, y, x + dx, y + dy, button=LEFT)

    def pmi_move_label(self, x: int, y: int, *, dx: int, dy: int) -> None:
        """PMI only: MB1 drag an annotation to move its placement."""
        self.drag(x, y, x + dx, y + dy, button=LEFT)

    def drafting_pan(self, x: int, y: int, *, dx: int, dy: int) -> None:
        """Drafting only: MB2 drag pans the sheet."""
        self.drag(x, y, x + dx, y + dy, button=MIDDLE)
