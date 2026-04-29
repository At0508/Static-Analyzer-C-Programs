#include "Diagnostic.hpp"

#include <sstream>

namespace csa {

std::string severityToString(Severity severity) {
    switch (severity) {
        case Severity::Info: return "info";
        case Severity::Warning: return "warning";
        case Severity::Error: return "error";
    }
    return "warning";
}

std::string jsonEscape(const std::string& text) {
    std::ostringstream out;
    for (char ch : text) {
        switch (ch) {
            case '"': out << "\\\""; break;
            case '\\': out << "\\\\"; break;
            case '\b': out << "\\b"; break;
            case '\f': out << "\\f"; break;
            case '\n': out << "\\n"; break;
            case '\r': out << "\\r"; break;
            case '\t': out << "\\t"; break;
            default:
                if (static_cast<unsigned char>(ch) < 0x20) {
                    out << "\\u00";
                    const char* hex = "0123456789abcdef";
                    out << hex[(ch >> 4) & 0xf] << hex[ch & 0xf];
                } else {
                    out << ch;
                }
        }
    }
    return out.str();
}

std::string diagnosticsToJson(const std::vector<Diagnostic>& diagnostics) {
    std::ostringstream out;
    out << "{\n  \"schema\": \"c-static-analyzer-debugger/v1\",\n";
    out << "  \"count\": " << diagnostics.size() << ",\n";
    out << "  \"findings\": [\n";
    for (size_t i = 0; i < diagnostics.size(); ++i) {
        const auto& d = diagnostics[i];
        out << "    {\n";
        out << "      \"rule_id\": \"" << jsonEscape(d.rule_id) << "\",\n";
        out << "      \"severity\": \"" << severityToString(d.severity) << "\",\n";
        out << "      \"file\": \"" << jsonEscape(d.file) << "\",\n";
        out << "      \"line\": " << d.line << ",\n";
        out << "      \"column\": " << d.column << ",\n";
        out << "      \"symbol\": \"" << jsonEscape(d.symbol) << "\",\n";
        out << "      \"message\": \"" << jsonEscape(d.message) << "\",\n";
        out << "      \"evidence\": \"" << jsonEscape(d.evidence) << "\",\n";
        out << "      \"advice\": \"" << jsonEscape(d.advice) << "\"\n";
        out << "    }" << (i + 1 == diagnostics.size() ? "\n" : ",\n");
    }
    out << "  ]\n}\n";
    return out.str();
}

} // namespace csa
