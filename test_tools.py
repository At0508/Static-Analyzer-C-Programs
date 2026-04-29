#include "AnalyzerEngine.hpp"
#include "SourceManager.hpp"

#include <algorithm>
#include <cctype>
#include <set>
#include <sstream>

namespace csa {

namespace {

bool isIdentStart(char c) {
    return std::isalpha(static_cast<unsigned char>(c)) || c == '_';
}

bool isIdentChar(char c) {
    return std::isalnum(static_cast<unsigned char>(c)) || c == '_';
}

int columnOf(const std::string& raw, const std::string& token) {
    auto pos = raw.find(token);
    return pos == std::string::npos ? firstNonSpaceColumn(raw) : static_cast<int>(pos + 1);
}

std::vector<std::string> extractIdentifiers(const std::string& line) {
    static const std::set<std::string> keywords = {
        "auto", "break", "case", "char", "const", "continue", "default", "do", "double", "else", "enum",
        "extern", "float", "for", "free", "goto", "if", "inline", "int", "long", "malloc", "calloc", "realloc",
        "register", "restrict", "return", "short", "signed", "sizeof", "static", "struct", "switch", "typedef",
        "union", "unsigned", "void", "volatile", "while", "NULL", "printf", "scanf", "size_t"
    };
    std::vector<std::string> out;
    for (size_t i = 0; i < line.size();) {
        if (!isIdentStart(line[i])) {
            ++i;
            continue;
        }
        size_t j = i + 1;
        while (j < line.size() && isIdentChar(line[j])) ++j;
        std::string name = line.substr(i, j - i);
        if (!keywords.count(name)) out.push_back(name);
        i = j;
    }
    return out;
}

bool containsWord(const std::string& line, const std::string& word) {
    for (size_t pos = line.find(word); pos != std::string::npos; pos = line.find(word, pos + 1)) {
        bool left_ok = pos == 0 || !isIdentChar(line[pos - 1]);
        bool right_ok = pos + word.size() >= line.size() || !isIdentChar(line[pos + word.size()]);
        if (left_ok && right_ok) return true;
    }
    return false;
}

bool hasTypeWord(const std::string& line) {
    static const std::vector<std::string> type_words = {"int", "char", "float", "double", "long", "short", "void", "size_t", "struct"};
    for (const auto& word : type_words) {
        if (containsWord(line, word)) return true;
    }
    return false;
}

std::string lastIdentifierBefore(const std::string& line, size_t pos) {
    if (pos == 0) return {};
    size_t i = pos;
    while (i > 0 && !isIdentChar(line[i - 1])) --i;
    size_t end = i;
    while (i > 0 && isIdentChar(line[i - 1])) --i;
    if (end <= i) return {};
    return line.substr(i, end - i);
}

std::string firstIdentifierAfter(const std::string& line, size_t pos) {
    size_t i = pos;
    while (i < line.size() && !isIdentStart(line[i])) ++i;
    if (i == line.size()) return {};
    size_t j = i + 1;
    while (j < line.size() && isIdentChar(line[j])) ++j;
    return line.substr(i, j - i);
}

int parsePositiveIntAfter(const std::string& line, size_t pos) {
    while (pos < line.size() && !std::isdigit(static_cast<unsigned char>(line[pos]))) ++pos;
    if (pos == line.size()) return -1;
    int value = 0;
    while (pos < line.size() && std::isdigit(static_cast<unsigned char>(line[pos]))) {
        value = value * 10 + (line[pos] - '0');
        ++pos;
    }
    return value;
}

size_t assignmentOperatorPos(const std::string& line) {
    for (size_t i = 0; i < line.size(); ++i) {
        if (line[i] != '=') continue;
        char left = i == 0 ? '\0' : line[i - 1];
        char right = i + 1 == line.size() ? '\0' : line[i + 1];
        if (left == '=' || left == '!' || left == '<' || left == '>' || right == '=') continue;
        return i;
    }
    return std::string::npos;
}

bool isTerminalLine(const std::string& line) {
    return containsWord(line, "return") || containsWord(line, "break") || containsWord(line, "continue");
}

} // namespace

AnalyzerEngine::AnalyzerEngine(AnalyzerOptions options) : options_(options) {}

void AnalyzerEngine::resetFunctionScope() {
    symbols_.clear();
}

void AnalyzerEngine::emit(std::string rule_id,
                          Severity severity,
                          int line,
                          int column,
                          std::string symbol,
                          std::string message,
                          std::string evidence,
                          std::string advice) {
    diagnostics_.push_back(Diagnostic{
        std::move(rule_id), severity, current_file_, line, column,
        std::move(symbol), std::move(message), trim(std::move(evidence)), std::move(advice)
    });
}

std::vector<Diagnostic> AnalyzerEngine::analyzeFile(const std::string& file_path) {
    SourceManager source(file_path);
    current_file_ = file_path;
    diagnostics_.clear();
    resetFunctionScope();

    if (!source.load()) {
        emit("IO_ERROR", Severity::Error, 1, 1, file_path,
             "could not open source file", file_path,
             "Verify the path and file permissions.");
        return diagnostics_;
    }

    bool previous_terminal = false;
    int brace_depth = 0;

    const auto& lines = source.lines();
    for (size_t index = 0; index < lines.size(); ++index) {
        int line_no = static_cast<int>(index + 1);
        std::string raw = lines[index];
        std::string line = trim(stripLineComment(raw));
        if (line.empty() || line.rfind("#", 0) == 0) continue;

        if (brace_depth == 0 && line.find('{') != std::string::npos) {
            resetFunctionScope();
            previous_terminal = false;
        }

        if (options_.enable_control_flow_checks) {
            scanControlFlowRules(line, raw, line_no, previous_terminal);
        }
        scanDeclarations(line, raw, line_no);
        scanAssignments(line, raw, line_no);
        if (options_.enable_memory_checks) {
            scanMemoryRules(line, raw, line_no);
            scanReturnStackAddress(line, raw, line_no);
        }
        if (options_.enable_numeric_checks) {
            scanNumericRules(line, raw, line_no);
            scanArrayBounds(line, raw, line_no);
        }
        scanUninitializedUses(line, raw, line_no);

        brace_depth += static_cast<int>(std::count(line.begin(), line.end(), '{'));
        brace_depth -= static_cast<int>(std::count(line.begin(), line.end(), '}'));
        if (brace_depth <= 0) {
            finalizeLeaks(line_no);
            brace_depth = 0;
            previous_terminal = false;
            resetFunctionScope();
        }
    }

    finalizeLeaks(static_cast<int>(lines.size()));
    std::sort(diagnostics_.begin(), diagnostics_.end(), [](const auto& a, const auto& b) {
        if (a.file != b.file) return a.file < b.file;
        if (a.line != b.line) return a.line < b.line;
        return a.column < b.column;
    });
    return diagnostics_;
}

void AnalyzerEngine::scanDeclarations(const std::string& line, const std::string& raw_line, int line_no) {
    if (line.find(';') == std::string::npos || !hasTypeWord(line)) return;

    size_t bracket = line.find('[');
    if (bracket != std::string::npos) {
        std::string name = lastIdentifierBefore(line, bracket);
        int size = parsePositiveIntAfter(line, bracket);
        if (!name.empty() && size >= 0) {
            SymbolState s;
            s.name = name;
            s.kind = "array";
            s.array = true;
            s.array_size = size;
            s.assigned = true;
            s.declared_line = line_no;
            symbols_[name] = s;
        }
        return;
    }

    size_t star = line.find('*');
    if (star != std::string::npos) {
        std::string name = firstIdentifierAfter(line, star + 1);
        if (!name.empty()) {
            SymbolState s;
            s.name = name;
            s.kind = "pointer";
            s.pointer = true;
            s.declared_line = line_no;
            size_t eq = assignmentOperatorPos(line);
            if (eq != std::string::npos) {
                std::string rhs = trim(line.substr(eq + 1));
                s.assigned = true;
                s.null_value = rhs.find("NULL") != std::string::npos || rhs == "0;";
                s.allocated = rhs.find("malloc") != std::string::npos || rhs.find("calloc") != std::string::npos || rhs.find("realloc") != std::string::npos;
            }
            symbols_[name] = s;
        }
        return;
    }

    auto ids = extractIdentifiers(line);
    if (ids.empty()) return;
    std::string name = ids.front();
    SymbolState s;
    s.name = name;
    s.kind = "scalar";
    s.declared_line = line_no;
    s.assigned = assignmentOperatorPos(line) != std::string::npos || line.find('{') != std::string::npos;
    symbols_[name] = s;
    if (!s.assigned && options_.enable_style_checks) {
        emit("UNINIT_DECL", Severity::Info, line_no, columnOf(raw_line, name), name,
             "local variable is declared without an initializer",
             raw_line,
             "Initialize local variables at declaration or before the first use.");
    }
}

void AnalyzerEngine::scanAssignments(const std::string& line, const std::string&, int) {
    size_t eq = assignmentOperatorPos(line);
    if (eq == std::string::npos) return;
    std::string lhs = lastIdentifierBefore(line, eq);
    if (lhs.empty()) return;
    std::string rhs = trim(line.substr(eq + 1));
    auto it = symbols_.find(lhs);
    if (it == symbols_.end()) return;
    it->second.assigned = true;
    it->second.freed = false;
    it->second.null_value = rhs.find("NULL") != std::string::npos || rhs == "0;";
    it->second.allocated = rhs.find("malloc") != std::string::npos || rhs.find("calloc") != std::string::npos || rhs.find("realloc") != std::string::npos;
}

void AnalyzerEngine::scanMemoryRules(const std::string& line, const std::string& raw_line, int line_no) {
    size_t free_pos = line.find("free");
    if (free_pos != std::string::npos) {
        size_t open = line.find('(', free_pos);
        size_t close = line.find(')', open == std::string::npos ? free_pos : open);
        if (open != std::string::npos && close != std::string::npos) {
            std::string name = trim(line.substr(open + 1, close - open - 1));
            auto it = symbols_.find(name);
            if (it != symbols_.end()) {
                if (it->second.freed) {
                    emit("DOUBLE_FREE", Severity::Error, line_no, columnOf(raw_line, name), name,
                         "pointer may be freed more than once",
                         raw_line,
                         "Set the pointer to NULL after free or ensure ownership has not already been released.");
                }
                it->second.freed = true;
                it->second.allocated = false;
                it->second.null_value = true;
            }
        }
        return;
    }

    for (const auto& [name, state] : symbols_) {
        if (!state.pointer) continue;
        bool deref = line.find("*" + name) != std::string::npos || line.find(name + "->") != std::string::npos;
        bool referenced = containsWord(line, name);
        if (state.freed && referenced) {
            emit("USE_AFTER_FREE", Severity::Error, line_no, columnOf(raw_line, name), name,
                 deref ? "pointer is dereferenced after free" : "freed pointer is referenced again",
                 raw_line,
                 "Do not dereference or pass a pointer after releasing its allocation.");
        } else if (state.null_value && deref) {
            emit("NULL_DEREF", Severity::Error, line_no, columnOf(raw_line, name), name,
                 "possible null pointer dereference",
                 raw_line,
                 "Guard the pointer with a null check or assign a valid allocation before use.");
        }
    }
}

void AnalyzerEngine::scanNumericRules(const std::string& line, const std::string& raw_line, int line_no) {
    for (size_t i = 0; i + 1 < line.size(); ++i) {
        if ((line[i] == '/' || line[i] == '%') && line[i + 1] != '/' && line[i + 1] != '*') {
            size_t j = i + 1;
            while (j < line.size() && std::isspace(static_cast<unsigned char>(line[j]))) ++j;
            if (j < line.size() && line[j] == '0') {
                size_t k = j + 1;
                if (k >= line.size() || !std::isdigit(static_cast<unsigned char>(line[k]))) {
                    emit("DIV_ZERO_LITERAL", Severity::Error, line_no, static_cast<int>(i + 1), "",
                         "literal division or modulo by zero",
                         raw_line,
                         "Validate denominators before division and avoid constant zero divisors.");
                    return;
                }
            }
        }
    }
}

void AnalyzerEngine::scanControlFlowRules(const std::string& line, const std::string& raw_line, int line_no, bool& previous_terminal) {
    bool condition = containsWord(line, "if") || containsWord(line, "while");
    if (condition && assignmentOperatorPos(line) != std::string::npos) {
        emit("ASSIGN_IN_CONDITION", Severity::Warning, line_no, columnOf(raw_line, "="), "",
             "assignment appears inside a condition",
             raw_line,
             "Use == for comparison or make the assignment explicit outside the condition.");
    }

    if (previous_terminal && line != "}" && line.rfind("else", 0) != 0) {
        emit("UNREACHABLE_CODE", Severity::Warning, line_no, firstNonSpaceColumn(raw_line), "",
             "statement may be unreachable after a terminal control-flow statement",
             raw_line,
             "Move this statement before return/break/continue or remove dead code.");
    }

    previous_terminal = isTerminalLine(line);
}

void AnalyzerEngine::scanUninitializedUses(const std::string& line, const std::string& raw_line, int line_no) {
    if (line.find(';') != std::string::npos && hasTypeWord(line)) return;
    std::string scan = line;
    size_t eq = assignmentOperatorPos(line);
    if (eq != std::string::npos) scan = line.substr(eq + 1);
    for (const auto& name : extractIdentifiers(scan)) {
        auto it = symbols_.find(name);
        if (it != symbols_.end() && !it->second.assigned && !it->second.array) {
            emit("UNINIT_USE", Severity::Warning, line_no, columnOf(raw_line, name), name,
                 "variable may be read before initialization",
                 raw_line,
                 "Assign a value before this read or initialize at declaration.");
        }
    }
}

void AnalyzerEngine::scanArrayBounds(const std::string& line, const std::string& raw_line, int line_no) {
    if (line.find(';') != std::string::npos && hasTypeWord(line)) return;
    for (const auto& [name, state] : symbols_) {
        if (!state.array || state.array_size < 0) continue;
        for (size_t pos = line.find(name + "["); pos != std::string::npos; pos = line.find(name + "[", pos + 1)) {
            size_t open = line.find('[', pos);
            int idx = parsePositiveIntAfter(line, open);
            if (idx >= state.array_size) {
                emit("ARRAY_OOB_LITERAL", Severity::Error, line_no, columnOf(raw_line, name), name,
                     "constant array index is outside declared bounds",
                     raw_line,
                     "For an array of size N, valid indices are 0 through N-1.");
            }
        }
    }
}

void AnalyzerEngine::scanReturnStackAddress(const std::string& line, const std::string& raw_line, int line_no) {
    size_t ret = line.find("return");
    size_t amp = line.find('&', ret == std::string::npos ? 0 : ret);
    if (ret == std::string::npos || amp == std::string::npos) return;
    std::string name = firstIdentifierAfter(line, amp + 1);
    if (name.empty()) return;
    auto it = symbols_.find(name);
    if (it != symbols_.end()) {
        emit("RETURN_STACK_ADDRESS", Severity::Error, line_no, columnOf(raw_line, name), name,
             "function returns the address of a local variable",
             raw_line,
             "Return by value, use caller-owned storage, or allocate with explicit ownership rules.");
    }
}

void AnalyzerEngine::finalizeLeaks(int final_line) {
    for (const auto& [name, state] : symbols_) {
        if (state.pointer && state.allocated && !state.freed) {
            emit("POSSIBLE_LEAK", Severity::Warning, final_line, 1, name,
                 "allocated pointer is not freed before leaving the current scope",
                 name,
                 "Call free on all owned allocations or transfer ownership clearly.");
        }
    }
}

} // namespace csa
