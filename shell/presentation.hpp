#pragma once

#include <optional>

namespace maple {

enum class Presentation { mobile, tablet, desktop };

struct Display {
    // The compositor supplies logical dimensions after scaling and rotation.
    unsigned width;
    unsigned height;
    bool touch;
    std::optional<Presentation> preference = std::nullopt;
};

// Evaluate each output independently. An attached mouse can serve an external
// monitor without switching the handset to desktop controls.
constexpr Presentation presentationFor(const Display& display)
{
    if (display.preference) {
        return *display.preference;
    }
    if (!display.touch) {
        return Presentation::desktop;
    }

    constexpr unsigned tabletMinShortEdge = 600;
    return display.width < tabletMinShortEdge || display.height < tabletMinShortEdge
        ? Presentation::mobile
        : Presentation::tablet;
}

} // namespace maple
