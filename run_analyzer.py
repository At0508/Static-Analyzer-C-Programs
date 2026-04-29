#include "AnalyzerEngine.hpp"
#include "Diagnostic.hpp"

#include <iostream>
#include <string>
#include <vector>

namespace {

void printHelp(const char* argv0) {
    std::cerr << "Usage: " << argv0 << " [--no-memory] [--no-control-flow] [--no-numeric] <file.c>...\n"
              << "\n"
              << "Outputs JSON diagnostics to stdout. Exit code is 1 when error-severity findings exist.\n";
}

} // namespace

int main(int argc, char** argv) {
    if (argc < 2) {
        printHelp(argv[0]);
        return 2;
    }

    csa::AnalyzerOptions options;
    std::vector<std::string> files;

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--help" || arg == "-h") {
            printHelp(argv[0]);
            return 0;
        }
        if (arg == "--no-memory") {
            options.enable_memory_checks = false;
            continue;
        }
        if (arg == "--no-control-flow") {
            options.enable_control_flow_checks = false;
            continue;
        }
        if (arg == "--no-numeric") {
            options.enable_numeric_checks = false;
            continue;
        }
        files.push_back(arg);
    }

    if (files.empty()) {
        printHelp(argv[0]);
        return 2;
    }

    csa::AnalyzerEngine engine(options);
    std::vector<csa::Diagnostic> all;
    for (const auto& file : files) {
        auto findings = engine.analyzeFile(file);
        all.insert(all.end(), findings.begin(), findings.end());
    }

    bool has_error = false;
    for (const auto& d : all) {
        if (d.severity == csa::Severity::Error) {
            has_error = true;
            break;
        }
    }

    std::cout << csa::diagnosticsToJson(all);
    return has_error ? 1 : 0;
}
