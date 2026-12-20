package com.smartspace.backend.entities;

import jakarta.persistence.AttributeConverter;
import jakarta.persistence.Converter;

@Converter(autoApply = true)
public class CommandStatusConverter implements AttributeConverter<CommandStatus, String> {

    @Override
    public String convertToDatabaseColumn(CommandStatus status) {
        return status == null ? null : status.getValue();
    }

    @Override
    public CommandStatus convertToEntityAttribute(String dbData) {
        return dbData == null ? null : CommandStatus.fromValue(dbData);
    }
}
