#include "SourceManager.hpp"

#include <algorithm>
#include <cctype>
#include <fstream>
#include <sstream>

namespace csa {

SourceManager::SourceManager(std::string path) : path_(std::move(path)) {}

bool SourceManager::load() {
    std::ifstream input(path_);
    if (!input) return false;
    std::string line;
    while (std::getline(input, line)) {
        lines_.push_back(line);
    }
    return true;
}

const std::string& SourceManager::path() const { return path_; }
const std::vector<std::string>& SourceManager::lines() const { return lines_; }

std::string SourceManager::lineAt(int one_based_line) const {
    if (one_based_line <= 0 || static_cast<size_t>(one_based_line) > lines_.size()) return {};
    return lines_[static_cast<size_t>(one_based_line - 1)];
}

std::string stripLineComment(const std::string& line) {
    bool in_single = false;
    bool in_double = false;
    for (size_t i = 0; i + 1 < line.size(); ++i) {
        if (line[i] == '\\') {
            ++i;
            continue;
        }
        if (!in_double && line[i] == '\'') in_single = !in_single;
        if (!in_single && line[i] == '"') in_double = !in_double;
        if (!in_single && !in_double && line[i] == '/' && line[i + 1] == '/') {
            return line.substr(0, i);
        }
    }
    return line;
}

std::string trim(const std::string& input) {
    auto begin = std::find_if_not(input.begin(), input.end(), [](unsigned char c) { return std::isspace(c); });
    auto end = std::find_if_not(input.rbegin(), input.rend(), [](unsigned char c) { return std::isspace(c); }).base();
    if (begin >= end) return {};
    return std::string(begin, end);
}

int firstNonSpaceColumn(const std::string& line) {
    for (size_t i = 0; i < line.size(); ++i) {
        if (!std::isspace(static_cast<unsigned char>(line[i]))) return static_cast<int>(i + 1);
    }
    return 1;
}

} // namespace csa
