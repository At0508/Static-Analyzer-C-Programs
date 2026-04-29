#pragma once

#include <string>
#include <vector>

namespace csa {

class SourceManager {
public:
    explicit SourceManager(std::string path);

    bool load();
    const std::string& path() const;
    const std::vector<std::string>& lines() const;
    std::string lineAt(int one_based_line) const;

private:
    std::string path_;
    std::vector<std::string> lines_;
};

std::string stripLineComment(const std::string& line);
std::string trim(const std::string& input);
int firstNonSpaceColumn(const std::string& line);

} // namespace csa
