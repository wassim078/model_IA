package com.aziz.demosec.dto.baby;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.util.List;

@Data
public class BabyDiseasePredictionRequestDTO {

    @NotNull
    private Long babyId;

    @NotEmpty
    private List<String> symptoms;

    private List<String> riskFactors;

    @Min(1)
    @Max(5)
    private Integer maxResults = 3;
}

