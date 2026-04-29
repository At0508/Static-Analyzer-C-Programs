#pragma once

#include <string>
#include <vector>

namespace csa {

enum class Severity { Info, Warning, Error };

struct Diagnostic {
    std::string rule_id;
    Severity severity;
    std::string file;
    int line = 1;
    int column = 1;
    std::string symbol;
    std::string message;
    std::string evidence;
    std::string advice;
};

std::string severityToString(Severity severity);
std::string jsonEscape(const std::string& text);
std::string diagnosticsToJson(const std::vector<Diagnostic>& diagnostics);

} // namespace csa
