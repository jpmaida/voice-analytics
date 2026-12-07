import numpy as np
import parselmouth


def extract_formants(samples, sr, settings):
    ceiling = min(settings.formant_max_frequency, sr / 2 * .98)
    sound = parselmouth.Sound(samples, sampling_frequency=sr)
    f = sound.to_formant_burg(time_step=settings.formant_time_step,
        max_number_of_formants=5, maximum_formant=ceiling,
        window_length=.025, pre_emphasis_from=50)
    times = f.xs()
    values = np.array([[f.get_value_at_time(i, t) for t in times] for i in (1,2,3)])
    bandwidths = np.array([[f.get_bandwidth_at_time(i, t) for t in times] for i in (1,2,3)])
    valid = np.isfinite(values) & (values > 0) & (values < ceiling) & np.isfinite(bandwidths) & (bandwidths > 0)
    return dict(formant_times=times, formants=values, formant_bandwidths=bandwidths, formant_valid=valid), ceiling
