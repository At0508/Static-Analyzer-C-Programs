#pragma once

#include "Diagnostic.hpp"

#include <string>
#include <unordered_map>
#include <vector>

namespace csa {

struct AnalyzerOptions {
    bool enable_memory_checks = true;
    bool enable_control_flow_checks = true;
    bool enable_numeric_checks = true;
    bool enable_style_checks = true;
};

class AnalyzerEngine {
public:
    explicit AnalyzerEngine(AnalyzerOptions options = {});
    std::vector<Diagnostic> analyzeFile(const std::string& file_path);

private:
    struct SymbolState {
        std::string name;
        std::string kind;
        bool pointer = false;
        bool array = false;
        int array_size = -1;
        bool assigned = false;
        bool allocated = false;
        bool freed = false;
        bool null_value = false;
        int declared_line = 0;
    };

    AnalyzerOptions options_;
    std::string current_file_;
    std::vector<Diagnostic> diagnostics_;
    std::unordered_map<std::string, SymbolState> symbols_;

    void resetFunctionScope();
    void emit(std::string rule_id,
              Severity severity,
              int line,
              int column,
              std::string symbol,
              std::string message,
              std::string evidence,
              std::string advice);

    void scanDeclarations(const std::string& line, const std::string& raw_line, int line_no);
    void scanAssignments(const std::string& line, const std::string& raw_line, int line_no);
    void scanMemoryRules(const std::string& line, const std::string& raw_line, int line_no);
    void scanNumericRules(const std::string& line, const std::string& raw_line, int line_no);
    void scanControlFlowRules(const std::string& line, const std::string& raw_line, int line_no, bool& previous_terminal);
    void scanUninitializedUses(const std::string& line, const std::string& raw_line, int line_no);
    void scanArrayBounds(const std::string& line, const std::string& raw_line, int line_no);
    void scanReturnStackAddress(const std::string& line, const std::string& raw_line, int line_no);
    void finalizeLeaks(int final_line);
};

} // namespace csa
