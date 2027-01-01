"""NX 2606 assembly viewport single-click / double-click objects.

Researched on Designcenter / NX 2606 (1832x1026) for the nx-must #1108
("assembly mode viewport single/double-click on the model") manual.  The
catalogue records every observed viewport click behaviour in an assembly:

* hover pre-highlights the whole component (red) and shows its occurrence
  name in the status bar and as a tooltip;
* a plain left click (MB1) selects the component occurrence (orange),
  **adds** it to the current selection (1 -> 2 -> 3 ... selected), shows the
  component quick toolbar and highlights the Assembly Navigator row; the
  displayed part / work part do not change;
* a click inside a subassembly selects the leaf component under the cursor
  (``asm_click_cap`` / ``asm_click_pin``) when Selection Scope is
  ``Entire Assembly``; with ``Within Work Part and Components`` or ``Within
  Work Part Only`` the top-level subassembly occurrence is selected instead;
* clicking empty space clears the selection;
* Shift+MB1 on a selected component deselects it ("deselected - total N");
* Ctrl+MB1 does not change the selection in the NX 2606 viewport (observed);
* a double click on a component makes it the **work part** in the context of
  the displayed assembly: the part tab changes to ``<part>.prt in Assembly
  <assembly>.prt``, the work-part geometry is drawn active and the other
  components turn ghost/white;
* once a component is the work part, a single click on its geometry selects
  its body / feature (``Block(1) selected``) while a single click on another
  component still selects that component occurrence; a double click on
  another component switches the work part to it; a double click on the
  work-part body opens the feature edit dialog (``Block``).

Everything is UI automation only: real left/Shift/Ctrl mouse clicks plus OCR
of the part tabs for the work-part context.  No NX SDK is imported.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re
from typing import Iterable, Sequence

__all__ = [
    "SelectionScope",
    "PartContext",
    "ViewportClickAction",
    "ASSEMBLY_VIEWPORT_ACTIONS",
    "ASSEMBLY_VIEWPORT_SCOPES",
    "AssemblyViewport",
]

SELECTION_SCOPE_ENTIRE_ASSEMBLY = "Entire Assembly"
SELECTION_SCOPE_WITHIN_WORK_PART_AND_COMPONENTS = "Within Work Part and Components"
SELECTION_SCOPE_WITHIN_WORK_PART_ONLY = "Within Work Part Only"


class SelectionScope(str, Enum):
    """The ``Selection Scope`` choices of the NX 2606 top border bar."""

    ENTIRE_ASSEMBLY = SELECTION_SCOPE_ENTIRE_ASSEMBLY
    WITHIN_WORK_PART_AND_COMPONENTS = SELECTION_SCOPE_WITHIN_WORK_PART_AND_COMPONENTS
    WITHIN_WORK_PART_ONLY = SELECTION_SCOPE_WITHIN_WORK_PART_ONLY

    @classmethod
    def coerce(cls, value: "SelectionScope | str") -> "SelectionScope":
        if isinstance(value, cls):
            return value
        text = str(value).strip().lower()
        for member in cls:
            if member.value.lower() == text:
                return member
        aliases = {
            "entire": cls.ENTIRE_ASSEMBLY,
            "assembly": cls.ENTIRE_ASSEMBLY,
            "work part and components": cls.WITHIN_WORK_PART_AND_COMPONENTS,
            "within work part and components": cls.WITHIN_WORK_PART_AND_COMPONENTS,
            "work part only": cls.WITHIN_WORK_PART_ONLY,
            "within work part only": cls.WITHIN_WORK_PART_ONLY,
        }
        if text in aliases:
            return aliases[text]
        raise ValueError(f"unknown selection scope {value!r}")


ASSEMBLY_VIEWPORT_SCOPES = tuple(scope.value for scope in SelectionScope)


@dataclass(frozen=True)
class PartContext:
    """The work/displayed part relationship of a part tab title."""

    work_part: str
    displayed_part: str
    in_assembly: bool

    def __str__(self) -> str:  # pragma: no cover - trivial
        if self.in_assembly:
            return f"{self.work_part} in Assembly {self.displayed_part}"
        return self.work_part

    def to_dict(self) -> dict:
        return {
            "work_part": self.work_part,
            "displayed_part": self.displayed_part,
            "in_assembly": self.in_assembly,
        }


def _strip_tab(text: str) -> str:
    value = str(text).strip()
    value = re.sub(r"\s*[x×X]\s*$", "", value)
    return value.strip()


def parse_part_tab(text: str) -> PartContext | None:
    """Parse ``<part>.prt in Assembly <assembly>.prt`` / ``<part>.prt``.

    The function tolerates OCR noise around the part names and returns
    ``None`` for tab-bar entries that are not part tabs (``Discovery Center``).
    """
    value = _strip_tab(text)
    if ".prt" not in value.lower():
        return None
    match = re.match(r"(.+?\.prt)\s+in\s+Assembly\s+(.+?\.prt)", value, re.I)
    if match is not None:
        return PartContext(match.group(1).strip(), match.group(2).strip(), True)
    match = re.match(r"(.+?\.prt)", value, re.I)
    if match is not None:
        return PartContext(match.group(1).strip(), match.group(1).strip(), False)
    return None


@dataclass(frozen=True)
class ViewportClickAction:
    """One discovered assembly viewport click operation."""

    name: str
    label: str
    gesture: str
    modifiers: tuple[str, ...]
    nx_effect: str
    evidence: tuple[str, ...] = ()
    selection_scope: str | None = None
    work_part_state: str = "any"  # any / assembly / component

    @property
    def chord(self) -> str:
        parts = list(self.modifiers)
        parts.append(self.gesture)
        return " + ".join(parts)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "label": self.label,
            "gesture": self.gesture,
            "modifiers": list(self.modifiers),
            "chord": self.chord,
            "nx_effect": self.nx_effect,
            "evidence": list(self.evidence),
            "selection_scope": self.selection_scope,
            "work_part_state": self.work_part_state,
        }


def _action(name: str, label: str, gesture: str, modifiers: Sequence[str],
            nx_effect: str, evidence: Sequence[str], *,
            scope: str | None = None, work_part_state: str = "any") -> ViewportClickAction:
    return ViewportClickAction(name, label, gesture, tuple(modifiers), nx_effect,
                               tuple(evidence), scope, work_part_state)


ASSEMBLY_VIEWPORT_ACTIONS: tuple[ViewportClickAction, ...] = (
    _action("hover_component", "悬停组件预高亮", "hover", (),
            "光标悬停在组件上：整个组件以红色预高亮，状态栏和提示框显示 "
            "'ASM_CLICK_XXX in asm_click_manual'，Assembly Navigator 行同步高亮。",
            ("nx-vc-02-hover-base.png",), work_part_state="assembly"),
    _action("click_component", "左键单击组件（选择组件）", "click", (),
            "选择光标下的整个组件（橙色），累加到当前选择集（1→2→3→4 selected），"
            "出现组件快捷工具栏；Assembly Navigator 行高亮，状态栏 '<组件名> selected'；"
            "显示部件/工作部件保持为顶层装配不变。",
            ("nx-vc-03-click-base.png", "nx-vc-04-click-post.png",
             "nx-vc-05-click-cap.png", "nx-vc-06-click-pin.png"),
            scope=SELECTION_SCOPE_ENTIRE_ASSEMBLY, work_part_state="assembly"),
    _action("click_nested_component", "左键单击子装配内的叶组件", "click", (),
            "在 Entire Assembly 范围下，单击子装配内的 cap/pin 时选择最深层叶组件"
            "（ASM_CLICK_CAP / ASM_CLICK_PIN），仅该组件高亮；父装配导航行同步标灰。",
            ("nx-vc-05-click-cap.png", "nx-vc-06-click-pin.png"),
            scope=SELECTION_SCOPE_ENTIRE_ASSEMBLY, work_part_state="assembly"),
    _action("click_nested_subassembly_scope", "子装配组件在缩小范围下的单击", "click", (),
            "Selection Scope 为 Within Work Part and Components 或 Within Work Part Only "
            "且工作部件为顶层装配时，单击 cap/pin 选择最近的顶层子装配 ASM_CLICK_SUB"
            "（cap 与 pin 一起高亮），而不是叶组件。",
            ("nx-vc-18-scope-wpc-click-pin.png", "nx-vc-19-scope-wpo-click-pin.png"),
            work_part_state="assembly"),
    # The remaining entries keep the default work_part_state="any" only where the
    # effect was observed in both the top-assembly and component work-part states.
    _action("click_empty", "左键单击空白处", "click", (),
            "清除当前选择（组件取消橙色高亮、快捷工具栏消失、状态栏清空）。",
            ("nx-vc-07-click-empty.png",), work_part_state="assembly"),
    _action("shift_click_component", "Shift+左键单击已选组件", "click", ("Shift",),
            "从选择集中移除该组件，状态栏 'deselected - total N'；"
            "Shift+左键单击未选组件不加入选择（实测选择集被清空）。",
            ("nx-vc-08-shift-deselect.png", "nx-vc-09-shift-unselected.png"),
            work_part_state="assembly"),
    _action("ctrl_click_component", "Ctrl+左键单击组件", "click", ("Ctrl",),
            "NX 2606 装配视口中 Ctrl+左键不改变选择集（既不加入也不移除）；"
            "多选直接左键依次单击即可。",
            ("nx-vc-10-ctrl-click-nochange.png",), work_part_state="assembly"),
    _action("double_click_component", "左键双击组件（设为工作部件）", "double-click", (),
            "把组件设为工作部件并在装配上下文中显示：部件标签变为 "
            "'<组件>.prt in Assembly <装配>.prt'，组件几何为活动显示、其余组件变白/半透明；"
            "Assembly Navigator 组件行加粗。",
            ("nx-vc-11-dblclick-base-workpart.png", "nx-vc-12-dblclick-cap-workpart.png"),
            work_part_state="assembly"),
    _action("click_workpart_geometry", "工作部件状态下单击其几何", "click", (),
            "单击活动组件自身的面/体：选择该部件的体或特征（状态栏 'Block(1) selected'，"
            "出现 Features.Block 快捷工具栏），而不是选择组件出现。",
            ("nx-vc-13-workpart-click-body.png",), work_part_state="component"),
    _action("click_other_component_in_workpart", "工作部件状态下单击其他组件", "click", (),
            "单击非工作部件组件：选择该组件出现（橙色，Assemblies.Component 快捷工具栏），"
            "工作部件保持不变。",
            ("nx-vc-14-workpart-click-other.png",), work_part_state="component"),
    _action("double_click_other_component_in_workpart", "工作部件状态下双击其他组件", "double-click", (),
            "把工作部件切换到被双击的组件：标签变为 '<另一组件>.prt in Assembly <装配>.prt'。",
            ("nx-vc-15-workpart-switch-pin.png",), work_part_state="component"),
    _action("double_click_workpart_geometry", "工作部件状态下双击其几何（编辑特征）", "double-click", (),
            "对工作部件的体/特征面双击：打开该特征的编辑对话框（本例 Block 对话框，"
            "Length 140 / Width 80 / Height 15）。",
            ("nx-vc-16-workpart-dblclick-edit.png",), work_part_state="component"),
)

_SCOPE_ALIASES = {name: name for name in ASSEMBLY_VIEWPORT_SCOPES}


class AssemblyViewport:
    """Callable assembly viewport click / double-click operations.

    ``op.assembly_viewport`` caches one instance per operator.  The methods
    send real NX mouse input at screen coordinates; the high-level helpers
    document the observed effect and return the corresponding
    :class:`ViewportClickAction` object.
    """

    def __init__(self, operator) -> None:
        self.operator = operator
        self.actions = ASSEMBLY_VIEWPORT_ACTIONS
        self._by_name = {action.name: action for action in self.actions}

    # ------------------------------------------------------------------ catalogue
    def find(self, name: str) -> ViewportClickAction:
        action = self._by_name.get(name)
        if action is None:
            raise LookupError(f"unknown assembly viewport action {name!r}")
        return action

    def actions_for(self, *, work_part_state: str | None = None,
                    selection_scope: str | SelectionScope | None = None) -> tuple[ViewportClickAction, ...]:
        result: list[ViewportClickAction] = []
        scope = None if selection_scope is None else SelectionScope.coerce(selection_scope).value
        for action in self.actions:
            if work_part_state is not None and action.work_part_state not in ("any", work_part_state):
                continue
            if scope is not None:
                if action.selection_scope not in (None, scope):
                    continue
                if (action.name == "click_nested_subassembly_scope"
                        and scope == SELECTION_SCOPE_ENTIRE_ASSEMBLY):
                    continue
            result.append(action)
        return tuple(result)

    def perform(self, name: str, x: int, y: int, *, settle: float = 0.35) -> ViewportClickAction:
        action = self.find(name)
        if action.gesture == "hover":
            self.hover(x, y, settle=settle)
        elif action.gesture == "double-click":
            self.double_click(x, y, settle=settle)
        elif "Shift" in action.modifiers:
            self.shift_click(x, y, settle=settle)
        elif "Ctrl" in action.modifiers:
            self.ctrl_click(x, y, settle=settle)
        else:
            self.click(x, y, settle=settle)
        return action

    # ------------------------------------------------------------------ primitives
    def hover(self, x: int, y: int, *, settle: float = 0.9) -> None:
        self.operator.move(x, y)
        self.operator.wait(settle)

    def click(self, x: int, y: int, *, settle: float = 0.35) -> None:
        self.operator.click(x, y, button="left")

    def shift_click(self, x: int, y: int, *, settle: float = 0.35) -> None:
        self.operator.modified_click(x, y, modifiers=("shift",))

    def ctrl_click(self, x: int, y: int, *, settle: float = 0.35) -> None:
        self.operator.modified_click(x, y, modifiers=("ctrl",))

    def double_click(self, x: int, y: int, *, settle: float = 5.0) -> None:
        """Double-click MB1 and wait for the work-part switch to complete.

        NX 2606 can take several seconds before the part tab changes to
        ``<component>.prt in Assembly <assembly>.prt``; the default wait is
        long enough for the 4-part test assembly.
        """
        self.operator.double_click(x, y)
        self.operator.wait(settle)

    # ------------------------------------------------------------------ NX operations
    def select(self, x: int, y: int) -> None:
        """MB1 click: select the component occurrence under the cursor (adds)."""
        self.click(x, y)

    def clear_selection(self, x: int, y: int) -> None:
        """MB1 click on empty viewport space: clear the selection."""
        self.click(x, y)

    def deselect(self, x: int, y: int) -> None:
        """Shift+MB1 on a selected component: remove it from the selection."""
        self.shift_click(x, y)

    def make_work_part(self, x: int, y: int) -> None:
        """Double-click a component: make it the work part in assembly context."""
        self.double_click(x, y)

    def edit_feature(self, x: int, y: int) -> None:
        """Double-click work-part geometry: open its feature edit dialog."""
        self.double_click(x, y)

    # ------------------------------------------------------------------ part context
    def part_tabs(self, lines: Iterable | None = None) -> list[tuple[str, PartContext]]:
        """Return ``(tab text, PartContext)`` for the part tabs on screen."""
        if lines is None:
            lines = self.operator.ocr(full_screen=True) if self._is_real_operator() else []
        result: list[tuple[str, PartContext]] = []
        for line in lines:
            text = getattr(line, "text", str(line))
            y = getattr(line, "y", 0)
            x = getattr(line, "x", 0)
            if not (165 <= y <= 215 and x > 300):
                continue
            context = parse_part_tab(text)
            if context is not None:
                result.append((text, context))
        return result

    def current_part_context(self) -> PartContext | None:
        """The active (right-most) part tab context, or ``None``."""
        tabs = self.part_tabs()
        if not tabs:
            return None
        return tabs[-1][1]

    def selection_scope(self) -> SelectionScope | None:
        """Read the Selection Scope label from the top border bar."""
        if not self._is_real_operator():
            return None
        for line in self.operator.ocr(full_screen=True):
            if line.y > 200:
                continue
            for scope in SelectionScope:
                if line.text.strip().lower().startswith(scope.value.lower()[:18]):
                    return scope
        return None

    def set_selection_scope(self, scope: "SelectionScope | str") -> SelectionScope:
        """Open the Selection Scope dropdown and choose ``scope`` via UI clicks."""
        target = SelectionScope.coerce(scope)
        if not self._is_real_operator():
            raise RuntimeError("set_selection_scope requires a live NXOperator")
        lines = self.operator.ocr(full_screen=True)
        combo = None
        for line in lines:
            if line.y > 200:
                continue
            text = line.text.strip().lower()
            for candidate in SelectionScope:
                if text.startswith(candidate.value.lower()[:18]):
                    combo = line
                    break
            if combo is not None:
                break
        if combo is None:
            raise LookupError("Selection Scope combo not found in the top border bar")
        self.operator.click(*combo.center)
        self.operator.wait(0.8)
        options = [l for l in self.operator.ocr(full_screen=True)
                   if l.y > combo.y - 20 and l.y < combo.y + 160]
        pick = next((l for l in options if l.text.strip().lower() == target.value.lower()), None)
        if pick is None:
            pick = next((l for l in options
                         if target.value.lower().split()[0] in l.text.lower()
                         and ("only" in l.text.lower()) == ("only" in target.value.lower())), None)
        if pick is None:
            raise LookupError(f"Selection Scope option {target.value!r} not found")
        self.operator.click(*pick.center)
        self.operator.wait(0.6)
        return target

    def _is_real_operator(self) -> bool:
        return hasattr(self.operator, "ocr") and hasattr(self.operator, "click")
