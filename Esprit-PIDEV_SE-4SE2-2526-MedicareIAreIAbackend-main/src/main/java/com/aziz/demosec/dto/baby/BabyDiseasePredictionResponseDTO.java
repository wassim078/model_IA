package com.aziz.demosec.dto.baby;

import lombok.Builder;
import lombok.Data;

import java.time.LocalDateTime;
import java.util.List;

@Data
@Builder
public class BabyDiseasePredictionResponseDTO {
    private Long babyId;
    private int ageMonths;
    private LocalDateTime generatedAt;
    private List<BabyDiseasePredictionItemDTO> predictions;
}

