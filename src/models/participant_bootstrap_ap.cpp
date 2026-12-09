// Python prepares score-descending rows. ends[i] marks the end of a score tie.
#include <cstdint>
#include <limits>

extern "C" void weighted_average_precision(
    const std::uint8_t* person, const std::uint8_t* label,
    const std::uint8_t* ends, int rows, const std::uint16_t* multiplicity,
    int people, int repeats, double* output
) {
    for (int repeat = 0; repeat < repeats; ++repeat) {
        const auto* weights = multiplicity + repeat * people;
        int seen = 0;
        int positives = 0;
        int tie_positives = 0;
        double numerator = 0.0;
        for (int row = 0; row < rows; ++row) {
            const int weight = weights[person[row]];
            seen += weight;
            tie_positives += label[row] * weight;
            if (ends[row]) {
                if (tie_positives) {
                    positives += tie_positives;
                    numerator += static_cast<double>(tie_positives) * positives / seen;
                    tie_positives = 0;
                }
            }
        }
        output[repeat] = positives ? numerator / positives : std::numeric_limits<double>::quiet_NaN();
    }
}
