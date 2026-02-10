# py2htsl.py
import ast
import sys
from typing import Any, List


# --------- IDE stubs (never executed by transpiler) ---------
team: Any = None
player: Any = None

# conditions
blockType: Any = None
damageAmount: Any = None
damageCause: Any = None
doingParkour: Any = None
fishingEnv: Any = None
globalvar: Any = None
hasItem: Any = None
hasPotion: Any = None
isItem: Any = None
isSneaking: Any = None
maxHealth: Any = None
placeholder: Any = None
isFlying: Any = None
health: Any = None
hunger: Any = None
var: Any = None
portal: Any = None
canPvp: Any = None
gamemode: Any = None
hasGroup: Any = None
hasPermission: Any = None
hasTeam: Any = None
teamvar: Any = None
inRegion: Any = None

# actions (just names so IDE is happy)
applyLayout: Any = None
applyPotion: Any = None
balanceTeam: Any = None
cancelEvent: Any = None
changeHealth: Any = None
hungerLevel: Any = None
changePlayerGroup: Any = None
clearEffects: Any = None
closeMenu: Any = None
actionBar: Any = None
displayMenu: Any = None
title: Any = None
enchant: Any = None
exit: Any = None
failParkour: Any = None
fullHeal: Any = None
xpLevel: Any = None
giveItem: Any = None
houseSpawn: Any = None
kill: Any = None
parkCheck: Any = None
pause: Any = None
sound: Any = None
removeItem: Any = None
resetInventory: Any = None
chat: Any = None
lobby: Any = None
compassTarget: Any = None
setTeam: Any = None
tp: Any = None
function: Any = None
consumeItem: Any = None
dropItem: Any = None
changeVelocity: Any = None
launchTarget: Any = None
playerWeather: Any = None
playerTime: Any = None
displayNametag: Any = None

# random block helper stub
def ht_random(actions: List[Any]):  # type: ignore[override]
    return actions


class PyToHTSL(ast.NodeVisitor):
    RAW_CONDITIONS = {
        "isFlying",
        "isSneaking",
        "doingParkour",
        "canPvp",
        "blockType",
        "damageAmount",
        "damageCause",
        "fishingEnv",
        "maxHealth",
        "placeholder",
        "health",
        "hunger",
        "portal",
        "gamemode",
        "hasGroup",
        "hasPermission",
        "hasTeam",
        "inRegion",
    }

    ACTION_NAMES = {
        "applyLayout",
        "applyPotion",
        "balanceTeam",
        "cancelEvent",
        "changeHealth",
        "hungerLevel",
        "changePlayerGroup",
        "clearEffects",
        "closeMenu",
        "actionBar",
        "displayMenu",
        "title",
        "enchant",
        "exit",
        "failParkour",
        "fullHeal",
        "xpLevel",
        "giveItem",
        "houseSpawn",
        "kill",
        "parkCheck",
        "pause",
        "sound",
        "removeItem",
        "resetInventory",
        "chat",
        "lobby",
        "compassTarget",
        "setTeam",
        "tp",
        "function",
        "consumeItem",
        "dropItem",
        "changeVelocity",
        "launchTarget",
        "playerWeather",
        "playerTime",
        "displayNametag",
    }

    def __init__(self, output_lines):
        self.lines = output_lines
        self.indent = 0

    def emit(self, line: str):
        self.lines.append("    " * self.indent + line)

    def blank(self):
        self.lines.append("")

    def emit_chat(self, content: str):
        self.emit(f'chat {{"{content}"}}')

    # ---------- print ----------

    def handle_print(self, call_node: ast.Call):
        if isinstance(call_node.func, ast.Name) and call_node.func.id == "print":
            args = call_node.args
            if not args:
                return
            arg0 = args[0]
            if isinstance(arg0, ast.Constant):
                text = arg0.value
                if isinstance(text, str):
                    self.emit(f'chat "{text}"')
            elif isinstance(arg0, ast.JoinedStr):
                inner = "".join(self.fstring_to_parts(arg0, placeholders=True))
                self.emit_chat(inner)
            else:
                self.emit('chat "[UNKNOWN EXPRESSION]"')

    # ---------- visitors ----------

    def visit_Module(self, node):
        for stmt in node.body:
            self.visit(stmt)

    def visit_Import(self, node):
        pass

    def visit_ImportFrom(self, node):
        pass

    def visit_Expr(self, node):
        self.visit(node.value)
        if isinstance(node.value, ast.Call):
            if isinstance(node.value.func, ast.Name) and node.value.func.id == "print":
                self.handle_print(node.value)
            else:
                self.handle_action_or_random(node.value)

    # ---------- actions & random ----------

    def handle_action_or_random(self, call: ast.Call):
        # random block: ht_random([lambda: ...])
        if isinstance(call.func, ast.Name) and call.func.id == "ht_random":
            if len(call.args) == 1 and isinstance(call.args[0], (ast.List, ast.Tuple)):
                self.emit("random {")
                self.indent += 1
                for elt in call.args[0].elts:
                    # expect lambda: <body>
                    if isinstance(elt, ast.Lambda) and isinstance(elt.body, ast.Call):
                        if isinstance(elt.body.func, ast.Name) and elt.body.func.id == "print":
                            self.handle_print(elt.body)
                        else:
                            self.handle_action_or_random(elt.body)
                self.indent -= 1
                self.emit("}")
                self.blank()
            return

        # simple one‑line actions:
        if isinstance(call.func, ast.Name) and call.func.id in self.ACTION_NAMES:
            name = call.func.id
            args = " ".join(self.arg_to_htsl(a) for a in call.args)
            if args:
                self.emit(f"{name} {args}")
            else:
                self.emit(name)
            self.blank()
            return

        # hypixel.applyLayout already handled separately

    def visit_Call(self, node):
        # only needed for hypixel.applyLayout via visit_Expr, but keep:
        if (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "hypixel"
            and node.func.attr == "applyLayout"
        ):
            if len(node.args) == 1 and isinstance(node.args[0], ast.Constant):
                layout = node.args[0].value
                self.emit(f'applyLayout "{layout}"')
                self.blank()

    def arg_to_htsl(self, node: ast.AST) -> str:
        if isinstance(node, ast.Constant):
            v = node.value
            if isinstance(v, bool):
                return "true" if v else "false"
            if isinstance(v, str):
                return f'"{v}"'
            return str(v)
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return self.condition_operand(node)
        return "(arg)"

    # ---------- for ----------

    def visit_For(self, node):
        if (
            isinstance(node.iter, ast.Call)
            and isinstance(node.iter.func, ast.Name)
            and node.iter.func.id == "enumerate"
            and len(node.iter.args) == 1
            and isinstance(node.iter.args[0], ast.Constant)
        ):
            loop_count = node.iter.args[0].value

            self.emit(f"loop {loop_count} index {{")
            self.indent += 1
            for stmt in node.body:
                if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                    if isinstance(stmt.value.func, ast.Name) and stmt.value.func.id == "print":
                        self.handle_print(stmt.value)
                    else:
                        self.handle_action_or_random(stmt.value)
                else:
                    self.visit(stmt)
            self.indent -= 1
            self.emit("}")
            self.blank()

    # ---------- if / elif / else ----------

    def visit_If(self, node: ast.If):
        cond_str = self.condition_to_htsl(node.test)
        self.emit(f"if and ({cond_str}) {{")
        self.indent += 1
        for stmt in node.body:
            self.visit(stmt)
        self.indent -= 1

        if node.orelse:
            if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
                elif_node = node.orelse[0]
                elif_cond = self.condition_to_htsl(elif_node.test)
                self.emit(f"}} else if and ({elif_cond}) {{")
                self.indent += 1
                for stmt in elif_node.body:
                    self.visit(stmt)
                self.indent -= 1
                if elif_node.orelse:
                    self.emit("} else {")
                    self.indent += 1
                    for stmt in elif_node.orelse:
                        self.visit(stmt)
                    self.indent -= 1
                    self.emit("}")
                else:
                    self.emit("}")
            else:
                self.emit("} else {")
                self.indent += 1
                for stmt in node.orelse:
                    self.visit(stmt)
                self.indent -= 1
                self.emit("}")
        else:
            self.emit("}")

        self.blank()

    def condition_to_htsl(self, node: ast.AST) -> str:
        if isinstance(node, ast.Compare):
            left = self.condition_operand(node.left)
            op = node.ops[0]
            right = self.condition_operand(node.comparators[0])
            if isinstance(op, ast.Eq):
                op_str = "=="
            elif isinstance(op, ast.NotEq):
                op_str = "!="
            elif isinstance(op, ast.Gt):
                op_str = ">"
            elif isinstance(op, ast.GtE):
                op_str = ">="
            elif isinstance(op, ast.Lt):
                op_str = "<"
            elif isinstance(op, ast.LtE):
                op_str = "<="
            else:
                op_str = "=="
            return f"{left} {op_str} {right}"

        if isinstance(node, ast.BoolOp):
            op = "and" if isinstance(node.op, ast.And) else "or"
            parts = [self.condition_to_htsl(v) for v in node.values]
            return f" {op} ".join(parts)

        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            inner = self.condition_to_htsl(node.operand)
            return f"not ({inner})"

        return self.condition_operand(node)

    def condition_operand(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            if node.id in self.RAW_CONDITIONS:
                return node.id
            if node.id.startswith("global_"):
                var_name = node.id[7:]
                return f"globalstat {var_name}"
            return f"stat {node.id}"

        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id == "player":
                return f"stat {node.attr}"
            if (
                isinstance(node.value, ast.Attribute)
                and isinstance(node.value.value, ast.Name)
                and node.value.value.id == "team"
            ):
                team_name = node.value.attr
                var_name = node.attr
                return f"teamstat {var_name} {team_name}"
            return f"{node.value.id}.{node.attr}"

        if isinstance(node, ast.Constant):
            v = node.value
            if isinstance(v, str):
                return f'"{v}"'
            return str(v)

        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                name = node.func.id
                args = " ".join(self.condition_operand(a) for a in node.args)
                return f"{name} {args}"
            return "(condcall)"

        return "(cond)"

    # ---------- f‑strings ----------

    def fstring_to_parts(self, node: ast.JoinedStr, placeholders: bool) -> List[str]:
        parts: List[str] = []
        for v in node.values:
            if isinstance(v, ast.Constant):
                if isinstance(v.value, str):
                    s = v.value.replace('"', "'")
                    parts.append(s)
            elif isinstance(v, ast.FormattedValue):
                if placeholders:
                    s = self.expr_into_placeholders(v.value)
                else:
                    s = self.condition_operand(v.value)
                parts.append(s)
        return parts

    def expr_into_placeholders(self, node) -> str:
        if isinstance(node, ast.Name):
            if node.id in ("i", "j"):
                return "index"
            if node.id.startswith("global_"):
                var_name = node.id[7:]
                return f"%stat.global/{var_name}%"
            return f"%stat.player/{node.id}%"

        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id == "player":
                return f"%stat.player/{node.attr}%"
            if (
                isinstance(node.value, ast.Attribute)
                and isinstance(node.value.value, ast.Name)
                and node.value.value.id == "team"
            ):
                team_name = node.value.attr
                var_name = node.attr
                return f"%stat.team/{var_name} {team_name}%"
            return f"{node.value.id}.{node.attr}"

        if isinstance(node, ast.Constant):
            v = node.value
            if isinstance(v, str):
                return f'"{v}"'
            return str(v)

        return "(expr)"

    # ---------- variables ----------

    def compile_assign_target(self, node):
        pieces = []
        current = node
        while isinstance(current, (ast.Attribute, ast.Subscript)):
            if isinstance(current, ast.Attribute):
                pieces.append(current.attr)
            elif isinstance(current, ast.Subscript):
                pass
            current = current.value
        pieces.append(current.id)
        *rest, lower_name = pieces[::-1]
        return lower_name, rest

    def normalize_var_name(self, name) -> str:
        if name.startswith("global_"):
            return name[7:]
        return name

    def compile_scope(self, scopes):
        if not scopes:
            return "global"
        elif scopes == ["player"]:
            return "player"
        elif len(scopes) >= 2 and scopes[0] == "team":
            team_name = scopes[1]
            return f"team:{team_name}"
        else:
            return None

    def value_to_htsl(self, node):
        if isinstance(node, ast.Constant):
            val = node.value
            if isinstance(val, bool):
                return "true" if val else "false"
            elif isinstance(val, str):
                return f'"{val}"'
            else:
                return str(val)
        elif isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.BinOp):
            left = self.value_to_htsl(node.left)
            right = self.value_to_htsl(node.right)
            if isinstance(node.op, ast.Add):
                return f"{left} + {right}"
            elif isinstance(node.op, ast.Sub):
                return f"{left} - {right}"
            else:
                return "(unsupported op)"
        else:
            return "(expr)"

    def visit_AnnAssign(self, node):
        self.visit_Assign(ast.Assign(targets=[node.target], value=node.value))

    def visit_Assign(self, node):
        if len(node.targets) != 1:
            return
        target = node.targets[0]
        value = node.value

        raw_name, scopes = self.compile_assign_target(target)
        var_name = self.normalize_var_name(raw_name)

        if isinstance(value, ast.Tuple) and len(value.elts) >= 1:
            val0 = value.elts[0]
            flag0 = value.elts[1] if len(value.elts) > 1 else ast.Constant(value=False)

            v0 = self.value_to_htsl(val0)
            f0 = self.value_to_htsl(flag0)

            if raw_name.startswith("global_"):
                self.emit(f"globalvar {var_name} set {v0} {f0}")
            elif len(scopes) >= 2 and scopes[0] == "team":
                team_name = scopes[1]
                self.emit(f"teamvar {var_name} {team_name} set {v0} {f0}")
            else:
                self.emit(f"var {var_name} set {v0} {f0}")
        else:
            v = self.value_to_htsl(value)
            if raw_name.startswith("global_"):
                self.emit(f"globalvar {var_name} set {v} false")
            elif len(scopes) >= 2 and scopes[0] == "team":
                team_name = scopes[1]
                self.emit(f"teamvar {var_name} {team_name} set {v} false")
            else:
                self.emit(f"var {var_name} set {v} false")

        self.blank()

    def visit_AugAssign(self, node):
        if not isinstance(node.op, (ast.Add, ast.Sub)):
            return
        op_name = "increment" if isinstance(node.op, ast.Add) else "decrement"
        raw_name, scopes = self.compile_assign_target(node.target)
        var_name = self.normalize_var_name(raw_name)

        if raw_name.startswith("global_"):
            self.emit(f"globalvar {var_name} {op_name} 1 false")
        elif len(scopes) >= 2 and scopes[0] == "team":
            team_name = scopes[1]
            self.emit(f"teamvar {var_name} {team_name} {op_name} 1 false")
        else:
            self.emit(f"var {var_name} {op_name} 1 false")

        self.blank()


def transpile_python_to_htsl(source: str) -> str:
    output: List[str] = ["// This file is converted with py2htsl.py. DO NOT EDIT BY HAND", ""]
    tree = ast.parse(source)
    transpiler = PyToHTSL(output)
    transpiler.visit(tree)
    return "\n".join(output).rstrip() + "\n"


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python py2htsl.py <input.py> <output.htsl>")
        sys.exit(1)

    in_path = sys.argv[1]
    out_path = sys.argv[2]

    with open(in_path, "r", encoding="utf-8") as f:
        py_code = f.read()

    ht_code = transpile_python_to_htsl(py_code)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(ht_code)
